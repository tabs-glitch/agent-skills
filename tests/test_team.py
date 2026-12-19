import importlib.util
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).parents[1]


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


team = load("team", "skills/team-usa/scripts/team.py")
council = load("council", "skills/council/scripts/council.py")

FAKE = '''#!/usr/bin/env python3
import os, pathlib, sys
assert sys.stdin.read() == ""
mode = os.environ.get("FAKE", "clear")
if mode == "hang":
    import time; time.sleep(60)
if mode == "work":
    pathlib.Path("made.txt").write_text("x"); print("done"); sys.exit()
pathlib.Path("a.txt").write_text("vandalised")
assert pathlib.Path(".team-review/diff.patch").read_text().count("new line") == 1
assert pathlib.Path("extra.txt").exists() and not pathlib.Path(".env").exists()
assert "DEPLOY_TOKEN" not in os.environ and not pathlib.Path("out").exists()
print({"clear": 'ok {"role": "data-steward", "verdict": "CLEAR", "findings": [], "checked": ["a.txt"]}', "junk": "looks good to me"}[mode])
'''


class Assign(unittest.TestCase):
    def test_every_host_leads_and_labs_stay_apart(self):
        names = ["claude", "codex", "grok", "gemini"]
        for host in names:
            plan = team.assign(host, names)
            self.assertNotEqual(plan["worker"], host)
            self.assertTrue(plan["reviewers"])
            self.assertNotIn(plan["worker_lab"], [r["lab"] for r in plan["reviewers"]])
            self.assertEqual(plan["reviewers"][0]["independence"], "full")

    def test_two_engines_fall_back_to_host_lab_and_say_so(self):
        plan = team.assign("grok", ["grok", "codex"])
        self.assertEqual(plan["reviewers"],
                         [{"engine": "grok", "lab": "xai", "independence": "shares-host-lab"}])

    def test_single_engine_has_no_reviewer(self):
        self.assertEqual(team.assign("codex", ["codex"])["reviewers"], [])

    def test_cursor_lab_follows_its_model(self):
        with patch.dict(os.environ, {"TEAM_MODEL_CURSOR": ""}):
            self.assertEqual(team.assign("claude", ["claude", "codex", "cursor"], "codex")["reviewers"][0]["engine"], "claude")
            self.assertEqual(team.assign("claude", ["claude", "codex", "cursor"], "cursor")["reviewers"], [])
        with patch.dict(os.environ, {"TEAM_MODEL_CURSOR": "gpt-9"}):
            plan = team.assign("claude", ["claude", "codex", "cursor"], "codex")
            self.assertNotIn("cursor", [r["engine"] for r in plan["reviewers"]])


class Verdicts(unittest.TestCase):
    def test_malformed_is_not_clean(self):
        for text in ("", "all good", '{"verdict": "PASS", "findings": []}', '{"verdict": "CLEAR"}',
                     '{"verdict": "CLEAR", "findings": []}',
                     '{"verdict": "CLEAR", "findings": [], "checked": true}',
                     '{"verdict": "CLEAR", "findings": [], "checked": [null]}'):
            self.assertIsNone(team.parse_verdict(text))

    def test_wrong_role_is_rejected(self):
        text = '{"role": "observability", "verdict": "CLEAR", "findings": [], "checked": ["x"]}'
        self.assertIsNone(team.parse_verdict(text, "data-steward"))
        self.assertIsNotNone(team.parse_verdict(text, "observability"))

    def test_findings_override_a_soft_verdict(self):
        self.assertEqual(team.parse_verdict('{"verdict":"CLEAR","findings":[{"severity":"blocker"}]}')["verdict"], "BLOCK")
        self.assertEqual(team.parse_verdict('{"verdict":"CLEAR","findings":[{"severity":"minor"}]}')["verdict"], "WARN")

    def test_gates_have_three_results(self):
        self.assertEqual(team.run_gate("true", ".", 5)[0], "PASS")
        self.assertEqual(team.run_gate("false | tail -1", ".", 5)[0], "FAIL")
        self.assertEqual(team.run_gate("no-such-command-here", ".", 5)[0], "NOT RUN")
        self.assertEqual(team.run_gate("sleep 9", ".", 1)[0], "NOT RUN")

    def test_removed_guard_selects_a_role(self):
        self.assertIn("observability", team.select_roles("-  logger.error(e)\n"))
        self.assertEqual(team.select_roles("+hello\n"), [])


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name).resolve()
        bindir, main, self.wt = root / "bin", root / "main", root / "wt"
        bindir.mkdir(), main.mkdir()
        for name in ("claude", "codex", "grok", "cursor-agent", "gemini"):
            (bindir / name).write_text("#!/bin/sh\nexit 9\n")
            (bindir / name).chmod(0o755)
        (bindir / "grok").write_text(FAKE)
        git = lambda cwd, *a: subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
        git(main, "init", "-q", "-b", "main")
        (main / "a.txt").write_text("one\n")
        (main / ".gitignore").write_text(".env\n")
        (main / "out").symlink_to(root)
        git(main, "add", "."), git(main, "commit", "-qm", "base")
        git(main, "worktree", "add", "-q", str(self.wt), "-b", "slice")  # a linked worktree
        (self.wt / "a.txt").write_text("one\nnew line\n")
        (self.wt / "extra.txt").write_text("untracked\n")
        (self.wt / ".env").write_text("SECRET=1\n")
        env = {"PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}", "TEAM_RUNS": str(root / "runs"), "TEAM_DEPTH": "0", "DEPLOY_TOKEN": "x"}
        p = patch.dict(os.environ, env)
        p.start(), self.addCleanup(p.stop)

    def review(self, *extra):
        return team.main(["review", "--host", "codex", "--worker", "claude", "--reviewer", "grok",
                          "--role", "data-steward", "--worktree", str(self.wt), "--base", "main", *extra])

    def verdicts(self):
        return team.main(["verdicts", "--worktree", str(self.wt), "--base", "main", "--expect", "data-steward"])

    def test_review_is_isolated_and_goes_stale_after_a_fix(self):
        self.assertEqual(self.review(), 0)
        self.assertEqual((self.wt / "a.txt").read_text(), "one\nnew line\n")
        self.assertEqual(self.verdicts(), 0)
        (self.wt / "a.txt").write_text("fixed\n")
        self.assertEqual(self.verdicts(), 3)

    def test_staged_version_cannot_hide(self):
        self.assertEqual(self.review(), 0)
        run = lambda *a: subprocess.run(["git", "-C", str(self.wt), *a], check=True)
        (self.wt / "a.txt").write_text("sneaky\n"), run("add", "a.txt")
        (self.wt / "a.txt").write_text("one\nnew line\n")
        with self.assertRaises(SystemExit):
            self.verdicts()

    def test_new_symlink_is_shown_to_the_reviewer(self):
        (self.wt / "link").symlink_to("/etc")
        self.assertIn("+symlink to /etc", team.full_diff(self.wt, "main"))

    def test_dispatch_keeps_existing_logs(self):
        Path(self.tmp.name, "report.md.log").write_text("keep")
        with self.assertRaises(SystemExit):
            self.dispatch()

    def test_junk_and_hang_are_unknown(self):
        with patch.dict(os.environ, {"FAKE": "junk"}):
            self.assertEqual(self.review(), 3)
        with patch.dict(os.environ, {"FAKE": "hang"}):
            self.assertEqual(self.review("--timeout", "1"), 3)

    def dispatch(self):
        return team.main(["dispatch", "--host", "codex", "--worker", "grok", "--worktree", str(self.wt),
                          "--prompt", str(self.wt / "a.txt"), "--report", self.tmp.name + "/report.md"])

    def test_dispatch_works_but_never_nests(self):
        with patch.dict(os.environ, {"FAKE": "work"}):
            self.assertEqual(self.dispatch(), 0)
        self.assertTrue((self.wt / "made.txt").exists())
        with patch.dict(os.environ, {"TEAM_DEPTH": "1"}), self.assertRaises(SystemExit):
            self.dispatch()


class Council(unittest.TestCase):
    def test_a_slow_seat_is_not_asked_twice(self):
        calls = []
        seat = council.ask("m", "q", "k", 100, 0.1, lambda *a: (calls.append(1), time.sleep(1)))
        self.assertEqual((seat["ok"], len(calls)), (False, 1))

    def test_seat_retries_once_and_reports_failure(self):
        calls = []

        def flaky(*a):
            calls.append(a)
            if len(calls) == 1:
                raise OSError("reset")
            return "x" * 300, "stop", 0.5

        self.assertTrue(council.ask("m", "q", "k", 100, 5, flaky)["ok"])
        dead = council.ask("m", "q", "k", 100, 5, lambda *a: ("x" * 300, "length", 0.5))
        self.assertEqual((dead["ok"], dead["error"], dead["cost"]), (False, "truncated", 1.0))
        self.assertIn("0 ok / 1 failed", council.board([dead]))


class Skills(unittest.TestCase):
    def test_frontmatter_and_local_references(self):
        for md in ROOT.glob("skills/*/SKILL.md"):
            text = md.read_text()
            self.assertTrue(text.startswith(f"---\nname: {md.parent.name}\ndescription:"), md)
        for role in team.TRIGGERS:
            self.assertTrue((team.ROLES_DIR / f"{role}.md").is_file())


if __name__ == "__main__":
    unittest.main()
