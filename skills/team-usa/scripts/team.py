#!/usr/bin/env python3
"""Host-agnostic plumbing for the team-usa skill.

Whichever agent loaded the skill is the HOST: it orchestrates. Other installed agent CLIs
become the worker and the reviewers. One rule survives every combination: a reviewer never
comes from the lab that wrote the code.

    team.py engines  [--probe]
    team.py assign   --host codex [--worker claude] [--probe]
    team.py roles    <worktree> [--base origin/main]
    team.py dispatch --host codex --worktree W --prompt task.md --report out.md
    team.py review   --host codex --worker claude --role data-steward --worktree W
    team.py verdicts --worktree W
    team.py gates    <worktree> "npm test" "npx tsc --noEmit"

Python standard library only. macOS and Linux.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
ROLES_DIR = KIT / "roles"
MAX_ARG_BYTES = 100_000  # Linux caps a single argv entry at 128 KiB


def _claude(prompt, cwd, write, model, report):
    mode = "acceptEdits" if write else "plan"
    return ["claude", "-p", "--permission-mode", mode, "--output-format", "text",
            *(["--model", model] if model else []), prompt]


def _codex(prompt, cwd, write, model, report):
    box = "workspace-write" if write else "read-only"
    return ["codex", "exec", "-s", box, "-C", str(cwd), "--skip-git-repo-check",
            *(["-m", model] if model else []), "-o", str(report), prompt]


def _grok(prompt, cwd, write, model, report):
    box = "workspace" if write else "read-only"
    return ["grok", "--no-auto-update", "--cwd", str(cwd), "--sandbox", box, "--always-approve",
            "--output-format", "plain", *(["-m", model] if model else []), "-p", prompt]


def _cursor(prompt, cwd, write, model, report):
    # Without -f, plan mode refuses shell commands. Keep it off: a reviewer only needs to read.
    mode = ["-f"] if write else ["--mode", "plan"]
    return ["cursor-agent", "-p", "--trust", "--output-format", "text", *mode,
            *(["--model", model] if model else []), prompt]


def _gemini(prompt, cwd, write, model, report):
    mode = "auto_edit" if write else "plan"
    return ["gemini", "--approval-mode", mode, "-o", "text",
            *(["-m", model] if model else []), "-p", prompt]


# name -> (binary, lab, command builder). Order is the preference order for assignments.
ENGINES = {
    "claude": ("claude", "anthropic", _claude),
    "codex": ("codex", "openai", _codex),
    "grok": ("grok", "xai", _grok),
    "cursor": ("cursor-agent", "cursor", _cursor),
    "gemini": ("gemini", "google", _gemini),
}


def model_for(name):
    """TEAM_MODEL_CODEX=... and friends. Unset means the CLI's own default."""
    return os.environ.get(f"TEAM_MODEL_{name.upper()}", "")


def lab_of(name):
    """Cursor serves several labs' models, so its lab depends on the model chosen."""
    if name == "cursor":
        m = model_for("cursor").lower()
        for needle, lab in (("gpt", "openai"), ("codex", "openai"), ("claude", "anthropic"),
                            ("sonnet", "anthropic"), ("opus", "anthropic"), ("haiku", "anthropic"),
                            ("fable", "anthropic"), ("gemini", "google"), ("grok", "xai"),
                            ("composer", "cursor")):
            if needle in m:
                return lab
        return "unknown"  # default or "auto" could be anyone; it must not count as independent
    return ENGINES[name][1]


def installed():
    return [n for n, (binary, _, _) in ENGINES.items() if shutil.which(binary)]


SECRET = re.compile(r"KEY|TOKEN|SECRET|PASSW|CREDENTIAL|DSN|DATABASE_URL|AUTH", re.I)
OWN_VARS = {"claude": ("ANTHROPIC_", "CLAUDE_"), "codex": ("OPENAI_", "CODEX_"),
            "grok": ("XAI_", "GROK_"), "cursor": ("CURSOR_",), "gemini": ("GEMINI_", "GOOGLE_")}


def child_env(name):
    """The caller's environment minus secret-looking variables that are not this engine's own."""
    env = {k: v for k, v in os.environ.items()
           if k.startswith(OWN_VARS[name]) or not SECRET.search(k)}
    return {**env, "TEAM_DEPTH": str(int(os.environ.get("TEAM_DEPTH", "0")) + 1)}


def stop(proc):
    """Stop the whole process group: agent CLIs start children of their own."""
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            pass


def call(name, prompt, cwd, *, write, timeout, log, report):
    """Run one engine. Returns (status, text); status is ok | timeout | failed | missing."""
    if len(prompt.encode()) > MAX_ARG_BYTES:
        raise SystemExit(f"prompt is over {MAX_ARG_BYTES} bytes; put long material in a file")
    log, report = Path(log).resolve(), Path(report).resolve()
    report.unlink(missing_ok=True)
    cmd = ENGINES[name][2](prompt, cwd, write, model_for(name), report)
    with open(log, "wb") as out, open(str(log) + ".err", "wb") as err:
        try:
            # stdin must be closed: an agent CLI waiting on an open stdin hangs silently forever.
            proc = subprocess.Popen(cmd, cwd=cwd, env=child_env(name), stdin=subprocess.DEVNULL, stdout=out,
                                    stderr=err, start_new_session=True)
        except FileNotFoundError:
            return "missing", ""
        try:
            rc = proc.wait(timeout)
        except subprocess.TimeoutExpired:
            stop(proc)
            return "timeout", ""
        except BaseException:
            stop(proc)
            raise
    if name != "codex":  # codex writes its own final message through -o
        shutil.copyfile(log, report)
    text = report.read_text(errors="replace").strip() if report.exists() else ""
    return ("ok" if rc == 0 and text else "failed"), text


def probe(name):
    with tempfile.TemporaryDirectory() as tmp:
        status, text = call(name, "Reply with exactly: ALIVE", tmp, write=False, timeout=75,
                            log=Path(tmp) / "log", report=Path(tmp) / "report")
    return status == "ok" and "ALIVE" in text


def alive(names, do_probe):
    if not do_probe:
        return list(names)
    with cf.ThreadPoolExecutor(5) as pool:
        return [n for n, up in zip(names, pool.map(probe, names)) if up]


def assign(host, names, worker=None):
    """Pick the worker and the reviewers. Pure, so it can be tested without any CLI."""
    if worker is None:
        others = [n for n in names if n != host and lab_of(n) not in (lab_of(host), "unknown")]
        worker = others[0] if others else host
    wlab, hlab = lab_of(worker), lab_of(host)
    pool = [n for n in names if n != worker and lab_of(n) not in (wlab, "unknown")]
    if wlab == "unknown":
        pool = []  # cannot prove independence from an author we cannot identify
    pool.sort(key=lambda n: lab_of(n) == hlab)  # the host's own lab is the last resort
    return {
        "host": host, "worker": worker, "worker_lab": wlab,
        "reviewers": [{"engine": n, "lab": lab_of(n),
                       "independence": "shares-host-lab" if lab_of(n) == hlab else "full"}
                      for n in pool],
    }


# --- git ------------------------------------------------------------------------------------

def git(cwd, *args, check=True, binary=False, data=None):
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, input=data)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(args)}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout if binary else r.stdout.decode(errors="replace").strip()


def toplevel(path):
    return Path(git(path, "rev-parse", "--show-toplevel"))


def state_id(top):
    """Identify HEAD plus uncommitted work, so verdicts from before a fix are never reused."""
    h = hashlib.sha256(git(top, "diff", "HEAD", "--binary", binary=True))
    for rel in untracked(top):
        p = top / rel
        h.update(f"{rel}\0{p.lstat().st_mode:o}\0".encode())
        h.update(os.readlink(p).encode() if p.is_symlink() else p.read_bytes())
    return f"{git(top, 'rev-parse', '--short=12', 'HEAD')}-{h.hexdigest()[:8]}"


def refuse_partly_staged(top):
    """The index may hold a version nobody reviewed, and that is what a commit would publish."""
    def names(*args):
        return set(git(top, "diff", "--name-only", *args).splitlines())
    both = names("--cached") & names()
    if both:
        raise SystemExit("staged and working versions differ, stage or unstage first: "
                         + ", ".join(sorted(both)))


def untracked(top):
    raw = git(top, "ls-files", "--others", "--exclude-standard", "-z", binary=True)
    return [os.fsdecode(x) for x in raw.split(b"\0") if x]


def run_dir(top, base, state):
    root = Path(os.environ.get("TEAM_RUNS", Path(tempfile.gettempdir()) / "team-usa-runs"))
    tag = hashlib.sha256(str(top).encode()).hexdigest()[:8]
    d = root / f"{top.name}-{tag}" / f"{state}-{merge_base(top, base)[:12]}"
    d.mkdir(parents=True, exist_ok=True, mode=0o700)
    return d


def disposable_copy(top, dst):
    """Independent snapshot of HEAD plus uncommitted work, without history or other branches.

    "Read-only" modes of agent CLIs usually gate edit tools, not every shell command, so a
    reviewer never gets the real tree. Ignored files (.env, node_modules) are not copied.
    Everything tracked by git is, including a secret someone committed.
    """
    dst.mkdir()
    git(dst, "init", "-q")
    git(dst, "fetch", "-q", "--no-tags", "--depth", "1", top.as_uri(), "+HEAD:refs/src-head")
    git(dst, "checkout", "-q", "--detach", "refs/src-head")
    patch = git(top, "diff", "HEAD", "--binary", binary=True)
    if patch.strip():
        git(dst, "apply", "--binary", "--whitespace=nowarn", "-", data=patch)
    for rel in untracked(top):
        src, out = top / rel, dst / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        if src.is_symlink():
            continue  # could point back at the real tree
        if src.is_file():
            shutil.copy2(src, out)
    root = dst.resolve()
    for folder, dirs, files in os.walk(dst):
        for link in (Path(folder) / n for n in dirs + files):
            if link.is_symlink() and (os.path.isabs(os.readlink(link))
                                      or not link.resolve().is_relative_to(root)):
                link.unlink()  # it would lead out of the copy


def merge_base(top, base):
    return git(top, "merge-base", base, "HEAD")


def full_diff(top, base):
    """Committed, uncommitted and untracked changes since the merge base."""
    parts = [git(top, "diff", merge_base(top, base), binary=True)]
    for rel in untracked(top):
        if (top / rel).is_symlink():
            parts.append(f"+++ b/{rel}\n+symlink to {os.readlink(top / rel)}\n".encode())
        else:
            parts.append(git(top, "diff", "--no-index", "--", os.devnull, rel,
                             check=False, binary=True))
    return b"".join(parts).decode(errors="replace")


# --- role selection --------------------------------------------------------------------------

# Matched against changed lines only. Removing a guard is as strong a signal as adding code.
TRIGGERS = {
    "data-steward": r"^\+\+\+ .*migrat|^[+-].*\b(CREATE|ALTER|DROP|TRUNCATE)\b|^[+-].*\b(DELETE FROM|ON CONFLICT|backfill|cursor|watermark)\b|^\+.*\.(update|delete|upsert|save)\w*\(",
    "observability": r"^[+-].*\b(catch|except)\b|^-.*\b(logger|console|log)\.|^\+.*\b(retry|fallback|setInterval|create_task|cron|queue)\b",
    "regression-auditor": r"^-.*\b(export|def|function|class|interface|type)\s+\w+|^-.*\b(assert|expect)\b|^\+\+\+ .*(api|routes?|contracts?)/",
    "runtime-reality": r"^\+\+\+ .*(Dockerfile|docker-compose|\.github/workflows|package\.json|pyproject\.toml|requirements|\.toml)|^[+-].*(process\.env|os\.environ|getenv)|^\+.*\b(sql`|execute\(|\.query\()",
    "boundary-values": r"^[+-].*\b(timezone|utcnow|Date|timedelta|slice|truncate|limit|page_size|pageSize|max\w*)\b|^[+-].*[<>]=?\s*[01]\b|^\+.*(@media|breakpoint)",
    "ownership-boundary": r"^\+.*(CREATE TABLE|pgTable\(|__tablename__|fetch\(.https?://|\bsend(Sms|Email|Message)\b)",
}


def select_roles(diff):
    return [r for r, pat in TRIGGERS.items() if re.search(pat, diff, re.M | re.I)]


# --- review ----------------------------------------------------------------------------------

def parse_verdict(text, role=None):
    """Last JSON object with a legal verdict. Anything malformed is UNKNOWN, never CLEAR."""
    found, dec, i = None, json.JSONDecoder(), 0
    while (i := text.find("{", i)) != -1:
        try:
            obj, end = dec.raw_decode(text, i)
        except json.JSONDecodeError:
            i += 1
            continue
        if isinstance(obj, dict) and "verdict" in obj:
            found = obj
        i = end
    if not found or found["verdict"] not in ("CLEAR", "WARN", "BLOCK"):
        return None
    findings = found.get("findings")
    if not isinstance(findings, list) or not all(isinstance(f, dict) for f in findings):
        return None
    if role and found.get("role") != role:
        return None
    checked = found.get("checked")
    if not findings and not (isinstance(checked, list) and any(
            isinstance(c, str) and c.strip() for c in checked)):
        return None  # "clean" without saying what was examined is not a review
    if any(f.get("severity") == "blocker" for f in findings):
        found["verdict"] = "BLOCK"
    elif findings and found["verdict"] == "CLEAR":
        found["verdict"] = "WARN"
    return found


def cmd_review(a):
    role_file = ROLES_DIR / f"{a.role}.md"
    if a.role not in TRIGGERS:
        raise SystemExit(f"unknown role {a.role}; choose from {', '.join(TRIGGERS)}")
    top = toplevel(a.worktree)
    refuse_partly_staged(top)
    before = state_id(top)
    out = run_dir(top, a.base, before)
    plan = assign(a.host, installed(), a.worker)
    options = [r for r in plan["reviewers"] if a.reviewer in (None, r["engine"])]
    result = {"role": a.role, "verdict": "UNKNOWN", "findings": [], "reviewer": None,
              "reason": f"no reviewer from a lab other than {plan['worker_lab']}"}
    diff = full_diff(top, a.base)
    if not diff.strip():
        raise SystemExit(f"nothing to review: no difference from {a.base}")
    for r in options:
        with tempfile.TemporaryDirectory(prefix="team-usa-") as tmp:
            tree = Path(tmp) / "tree"
            disposable_copy(top, tree)
            brief = tree / ".team-review"
            brief.mkdir()
            (brief / "diff.patch").write_text(diff)
            text = (ROLES_DIR / "CONTRACT.md").read_text() + "\n\n" + role_file.read_text()
            text += f"\n\n## This run\n\n- Merge base: `{merge_base(top, a.base)}`\n"
            if a.task:
                text += "\n## TASK given to the worker\n\n" + Path(a.task).read_text()
            if a.claims:
                text += "\n## CLAIMS made by the worker (verify, do not trust)\n\n" + Path(a.claims).read_text()
            registry = top / "ownership.yaml"
            text += ("\n\nThe ownership registry is `ownership.yaml` in the repository root.\n"
                     if registry.exists() else "\n\nThere is no ownership registry in this repository.\n")
            (brief / "brief.md").write_text(text)
            status, answer = call(
                r["engine"],
                "You are a read-only code reviewer. Read .team-review/brief.md and "
                ".team-review/diff.patch in the current directory, inspect the surrounding code, "
                "and answer with only the JSON object the brief defines. Do not edit files.",
                tree, write=False, timeout=a.timeout,
                log=out / f"{a.role}.{r['engine']}.log", report=out / f"{a.role}.{r['engine']}.txt")
            answer = answer.replace(os.path.realpath(tree) + "/", "").replace(str(tree) + "/", "")
        parsed = parse_verdict(answer, a.role) if status == "ok" else None
        if parsed:
            result = {**parsed, "role": a.role, "reviewer": r["engine"], "reviewer_lab": r["lab"],
                      "independence": r["independence"]}
            break
        result["reason"] = f"{r['engine']}: " + ("no valid JSON verdict" if status == "ok" else status)
        print(f"{a.role}: {result['reason']}", file=sys.stderr)
    if state_id(top) != before:
        result.update(verdict="UNKNOWN", reason="the worktree changed during the review")
    result["state"] = before
    (out / f"{a.role}.verdict.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return {"CLEAR": 0, "WARN": 1, "BLOCK": 2}.get(result["verdict"], 3)


def cmd_verdicts(a):
    top = toplevel(a.worktree)
    refuse_partly_staged(top)
    rows = [json.loads(p.read_text()) for p in sorted(run_dir(top, a.base, state_id(top)).glob("*.verdict.json"))]
    missing = sorted(set(a.expect or select_roles(full_diff(top, a.base))) - {r["role"] for r in rows})
    for r in rows:
        print(f"{r['verdict']:8} {r['role']:20} by {r.get('reviewer') or '-'} "
              f"({len(r['findings'])} findings) {r.get('reason', '')}")
        for f in r["findings"]:
            print(f"   [{f.get('severity')}] {f.get('file')}:{f.get('line')} {f.get('claim')}")
    for m in missing:
        print(f"MISSING  {m:20} this role has not reviewed the current state")
    if not rows and not missing:
        print("no roles selected and no verdicts recorded for the current state")
        return 3
    seen = {r["verdict"] for r in rows}
    if "BLOCK" in seen:
        return 2
    return 3 if missing or seen - {"CLEAR", "WARN"} else 1 if "WARN" in seen else 0


def cmd_dispatch(a):
    if int(os.environ.get("TEAM_DEPTH", "0")) > 0:
        raise SystemExit("refusing to dispatch from inside a dispatched agent")
    top, plan = toplevel(a.worktree), assign(a.host, alive(installed(), a.probe), a.worker)
    worker = plan["worker"]
    for f in (a.report, f"{a.report}.log", f"{a.report}.log.err"):
        if Path(f).exists():
            raise SystemExit(f"{f} already exists; choose a new report name")
    if worker == a.host:
        print("no engine from another lab is available: implement this slice yourself")
        return 4
    prompt = Path(a.prompt).read_text()
    log = Path(str(a.report) + ".log")
    print(f"worker={worker} lab={plan['worker_lab']} log={log}", flush=True)
    started, before = time.time(), state_id(top)
    status, _ = call(worker, prompt, top, write=True, timeout=a.timeout, log=log, report=a.report)
    print(f"status={status} seconds={int(time.time() - started)} "
          f"worktree_changed={state_id(top) != before} report={a.report}")
    if status != "ok":
        print("this slice was NOT completed; read the log before deciding what to keep")
    return 0 if status == "ok" else 5


def run_gate(command, cwd, timeout):
    """PASS | FAIL | NOT RUN. A gate that could not start has not passed."""
    proc = subprocess.Popen(["bash", "-o", "pipefail", "-c", command], cwd=cwd,
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, start_new_session=True)
    try:
        out = proc.communicate(timeout=timeout)[0].decode(errors="replace")
    except subprocess.TimeoutExpired:
        stop(proc)
        proc.communicate()
        return "NOT RUN", f"timed out after {timeout}s"
    if proc.returncode == 0:
        return "PASS", out
    return ("NOT RUN" if proc.returncode in (126, 127) else "FAIL"), out


def cmd_gates(a):
    states = []
    for g in a.gate:
        state, out = run_gate(g, a.worktree, a.timeout)
        states.append(state)
        print(f"{state:8} {g}")
        if state != "PASS":
            print("\n".join("    " + line for line in out.splitlines()[-15:]))
    return 0 if set(states) == {"PASS"} else 1 if "FAIL" in states else 3


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    names = list(ENGINES)

    def add(name, host=False, tree=False):
        s = sub.add_parser(name)
        if host:
            s.add_argument("--host", required=True, choices=names, help="the engine running this skill")
            s.add_argument("--worker", choices=names)
        if tree:
            s.add_argument("--worktree", default=".")
        return s

    add("engines").add_argument("--probe", action="store_true")
    add("assign", host=True).add_argument("--probe", action="store_true")
    s = add("roles")
    s.add_argument("worktree")
    s.add_argument("--base", default="origin/main")
    s = add("dispatch", host=True, tree=True)
    s.add_argument("--prompt", required=True)
    s.add_argument("--report", required=True)
    s.add_argument("--timeout", type=int, default=5400)
    s.add_argument("--probe", action="store_true")
    s = add("review", host=True, tree=True)
    s.add_argument("--role", required=True)
    s.add_argument("--base", default="origin/main")
    s.add_argument("--reviewer", choices=names)
    s.add_argument("--task")
    s.add_argument("--claims")
    s.add_argument("--timeout", type=int, default=900)
    s = add("verdicts", tree=True)
    s.add_argument("--base", default="origin/main")
    s.add_argument("--expect", nargs="*")
    s = add("gates")
    s.add_argument("worktree")
    s.add_argument("gate", nargs="+")
    s.add_argument("--timeout", type=int, default=900)
    a = p.parse_args(argv)

    if a.cmd == "review" and not a.worker:
        p.error("review needs --worker: the engine that wrote the code (use the host if it did)")
    if a.cmd == "engines":
        up = alive(installed(), a.probe)
        for n in names:
            state = ("alive" if a.probe else "installed") if n in up else \
                    ("no answer" if n in installed() else "not installed")
            print(f"{n:8} {lab_of(n):10} {state}")
        return 0
    if a.cmd == "assign":
        plan = assign(a.host, alive(installed(), a.probe), a.worker)
        print(json.dumps(plan, indent=2))
        return 0 if plan["reviewers"] else 4
    if a.cmd == "roles":
        print("\n".join(select_roles(full_diff(toplevel(a.worktree), a.base))))
        return 0
    return {"dispatch": cmd_dispatch, "review": cmd_review,
            "verdicts": cmd_verdicts, "gates": cmd_gates}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
