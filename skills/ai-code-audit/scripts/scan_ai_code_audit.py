#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import hashlib
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

IGNORE_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "coverage",
    ".next",
    ".nuxt",
    ".pytest_cache",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".tasks",
    "playwright-report",
    "test-results",
}

IGNORE_PATH_SEQUENCES = {
    (".claude", "worktrees"),
    (".codex", "worktrees"),
}

TEXT_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".go",
    ".rs",
    ".java",
    ".rb",
    ".php",
    ".sh",
    ".html",
    ".css",
    ".scss",
    ".sql",
    ".json",
    ".yml",
    ".yaml",
    ".toml",
    ".md",
}

CODE_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".go",
    ".rs",
    ".java",
    ".rb",
    ".php",
    ".sh",
    ".html",
    ".css",
    ".scss",
    ".sql",
}

MONOLITH_THRESHOLDS = {
    ".py": 800,
    ".js": 700,
    ".jsx": 700,
    ".ts": 700,
    ".tsx": 600,
    ".go": 700,
    ".rs": 700,
    ".java": 900,
    ".rb": 700,
    ".php": 900,
    ".sh": 300,
    ".html": 1200,
    ".css": 900,
    ".scss": 900,
    ".sql": 500,
}

DANGEROUS_PATTERNS = {
    "flask_debug_true": re.compile(r"\bdebug\s*=\s*True\b"),
    "listen_all_interfaces": re.compile(r'0\.0\.0\.0|host\s*=\s*["\']0\.0\.0\.0["\']'),
    "eval": re.compile(r"\beval\s*\("),
    # Avoid treating RegExp.exec() and other ordinary method calls as shell
    # execution. This intentionally targets the common Node child-process
    # spellings plus a directly imported exec/execSync binding.
    "exec": re.compile(
        r"(?<![\w.])exec(?:Sync)?\s*\(|"
        r"\b(?:child_process|childProcess)\.exec(?:Sync)?\s*\("
    ),
    "pickle_loads": re.compile(r"\bpickle\.(load|loads)\s*\("),
    "yaml_load": re.compile(r"\byaml\.load\s*\("),
    "shell_true": re.compile(r"\bshell\s*=\s*True\b"),
    "os_system": re.compile(r"\bos\.system\s*\("),
}

ENV_VAR_PATTERN = re.compile(r'os\.environ\.(?:get|\__getitem__)\(\s*["\']([A-Z0-9_]+)["\']')
ENV_BRACKET_PATTERN = re.compile(r'os\.environ\[\s*["\']([A-Z0-9_]+)["\']\s*\]')
NETWORK_PATTERN = re.compile(r"\b(requests|httpx|urllib|aiohttp)\.")
ENTRYPOINT_PATTERN = re.compile(r'if\s+__name__\s*==\s*["\']__main__["\']')

TOP_LEVEL_CALL_TARGETS = {
    "requests.get",
    "requests.post",
    "requests.put",
    "requests.patch",
    "requests.delete",
    "httpx.get",
    "httpx.post",
    "httpx.put",
    "httpx.patch",
    "httpx.delete",
    "subprocess.run",
    "subprocess.Popen",
    "subprocess.call",
    "subprocess.check_call",
    "subprocess.check_output",
    "os.system",
    "app.run",
    "uvicorn.run",
}


def is_test_file(path: Path) -> bool:
    parts = set(path.parts)
    name = path.name.lower()
    return (
        "tests" in parts
        or name.startswith("test_")
        or name.endswith("_test.py")
        or name.endswith((".spec.ts", ".spec.tsx", ".spec.js", ".spec.jsx"))
        or name.endswith((".test.ts", ".test.tsx", ".test.js", ".test.jsx"))
    )


def should_skip(path: Path) -> bool:
    parts = path.parts
    if any(part in IGNORE_DIRS for part in parts):
        return True
    return any(
        tuple(parts[index:index + len(sequence)]) == sequence
        for sequence in IGNORE_PATH_SEQUENCES
        for index in range(len(parts) - len(sequence) + 1)
    )


def _git_root(path: Path) -> Path:
    cwd = path if path.is_dir() else path.parent
    result = subprocess.run(
        ["git", "-C", str(cwd), "rev-parse", "--show-toplevel"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise RuntimeError(f"--tracked requires a Git worktree: {path}")
    return Path(result.stdout.strip()).resolve()


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _tracked_candidates(target: Path, cache: dict[Path, list[Path]]) -> list[Path]:
    git_root = _git_root(target)
    if git_root not in cache:
        result = subprocess.run(
            ["git", "-C", str(git_root), "ls-files", "-z"],
            check=False,
            capture_output=True,
        )
        if result.returncode != 0:
            raise RuntimeError(f"git ls-files failed for {git_root}")
        cache[git_root] = [
            (git_root / raw.decode("utf-8", errors="surrogateescape")).resolve()
            for raw in result.stdout.split(b"\0")
            if raw
        ]
    if target.is_file():
        return [target] if target in cache[git_root] else []
    return [candidate for candidate in cache[git_root] if _is_within(candidate, target)]


def collect_files(inputs: list[str], *, tracked_only: bool = False) -> list[Path]:
    files: list[Path] = []
    seen: set[Path] = set()
    tracked_cache: dict[Path, list[Path]] = {}
    for raw in inputs:
        root = Path(raw).resolve()
        if not root.exists():
            continue
        if tracked_only:
            candidates = _tracked_candidates(root, tracked_cache)
        elif root.is_file():
            candidates = [root]
        else:
            candidates = [
                p for p in root.rglob("*")
                if p.is_file() and not should_skip(p) and p.suffix.lower() in TEXT_EXTENSIONS
            ]
        for candidate in candidates:
            if (
                candidate.is_file()
                and not should_skip(candidate)
                and candidate.suffix.lower() in TEXT_EXTENSIONS
                and candidate not in seen
            ):
                files.append(candidate)
                seen.add(candidate)
    return sorted(files)


def safe_read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def line_count(text: str) -> int:
    return 0 if not text else text.count("\n") + 1


def rel(path: Path, base: Path) -> str:
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def get_call_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = get_call_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return None


def is_main_guard(node: ast.If) -> bool:
    test = node.test
    if not isinstance(test, ast.Compare):
        return False
    if len(test.ops) != 1 or not isinstance(test.ops[0], ast.Eq):
        return False
    left = test.left
    right = test.comparators[0] if test.comparators else None
    return (
        isinstance(left, ast.Name)
        and left.id == "__name__"
        and isinstance(right, ast.Constant)
        and right.value == "__main__"
    )


def analyze_python_ast(text: str) -> dict[str, list[tuple[int, str]]]:
    results: dict[str, list[tuple[int, str]]] = {
        "top_level_calls": [],
        "top_level_network_calls": [],
        "dangerous_patterns": [],
        "broad_exception_handlers": [],
    }
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return results

    for node in tree.body:
        if isinstance(node, ast.If) and is_main_guard(node):
            continue
        call: ast.Call | None = None
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            call = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.value, ast.Call):
            call = node.value

        if call is None:
            continue

        name = get_call_name(call.func)
        if not name:
            continue
        if name in TOP_LEVEL_CALL_TARGETS:
            results["top_level_calls"].append((getattr(node, "lineno", 1), name))
        if name.startswith("requests.") or name.startswith("httpx."):
            results["top_level_network_calls"].append((getattr(node, "lineno", 1), name))

    # Regexes over raw Python source turn comments, docstrings, and test prose
    # such as "assert shell=True is absent" into production-safety leads. Use
    # the AST for Python so these signals correspond to executable calls.
    call_labels = {
        "eval": "eval",
        "exec": "exec",
        "pickle.load": "pickle_loads",
        "pickle.loads": "pickle_loads",
        "yaml.load": "yaml_load",
        "os.system": "os_system",
    }
    seen: set[tuple[str, int]] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = get_call_name(node.func) or ""
        lineno = getattr(node, "lineno", 1)
        label = call_labels.get(name)
        if label:
            seen.add((label, lineno))
        for keyword in node.keywords:
            if keyword.arg == "shell" and isinstance(keyword.value, ast.Constant) and keyword.value.value is True:
                seen.add(("shell_true", lineno))
            if keyword.arg == "debug" and isinstance(keyword.value, ast.Constant) and keyword.value.value is True:
                seen.add(("flask_debug_true", lineno))
            if keyword.arg in {"host", "address"} and isinstance(keyword.value, ast.Constant) and keyword.value.value == "0.0.0.0":
                seen.add(("listen_all_interfaces", lineno))
        if (
            name.rsplit(".", 1)[-1] in {"bind", "listen", "run", "serve"}
            and any(isinstance(arg, ast.Constant) and arg.value == "0.0.0.0" for arg in node.args)
        ):
            seen.add(("listen_all_interfaces", lineno))
    results["dangerous_patterns"] = sorted(
        ((lineno, label) for label, lineno in seen),
        key=lambda item: (item[0], item[1]),
    )

    # A broad handler is not exception swallowing when it unconditionally or
    # conditionally re-raises/wraps the error. Keep it as a manual lead only
    # when the handler contains no raise at all. This removes cleanup+raise
    # false positives while retaining empty/default-return fallbacks.
    broad_handlers: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        is_broad = node.type is None or (
            isinstance(node.type, ast.Name) and node.type.id == "Exception"
        )
        if not is_broad:
            continue
        has_raise = any(
            isinstance(child, ast.Raise)
            for statement in node.body
            for child in ast.walk(statement)
        )
        if not has_raise:
            broad_handlers.append((getattr(node, "lineno", 1), "broad_except"))
    results["broad_exception_handlers"] = broad_handlers

    return results


def normalize_for_hash(text: str, suffix: str) -> str:
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if suffix == ".py" and line.startswith("#"):
            continue
        if suffix in {".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs", ".php"} and line.startswith("//"):
            continue
        lines.append(line)
    return "\n".join(lines)


def print_section(title: str) -> None:
    print(f"\n## {title}")


def print_bullets(items: list[str], limit: int | None = None) -> None:
    shown = items if limit is None else items[:limit]
    for item in shown:
        print(f"- {item}")
    if limit is not None and len(items) > limit:
        print(f"- ... and {len(items) - limit} more")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scan a repo or subtree for high-signal AI-generated code risks."
    )
    parser.add_argument(
        "paths",
        nargs="*",
        default=["."],
        help="One or more files or directories to scan. Defaults to the current directory.",
    )
    parser.add_argument(
        "--tracked",
        action="store_true",
        help=(
            "Scan only files returned by git ls-files. Use for the canonical "
            "repo pass so untracked worktree mirrors and generated output do not pollute findings."
        ),
    )
    args = parser.parse_args()

    roots = [Path(p).resolve() for p in args.paths]
    base = roots[0] if len(roots) == 1 and roots[0].is_dir() else Path.cwd().resolve()
    try:
        files = collect_files(args.paths, tracked_only=args.tracked)
    except RuntimeError as exc:
        print("# AI Code Audit Scan")
        print(f"\nTracked scan unavailable: {exc}")
        return 2
    if not files:
        print("# AI Code Audit Scan")
        print("\nNo supported files found.")
        return 0

    code_files = [p for p in files if p.suffix.lower() in CODE_EXTENSIONS]
    test_files = [p for p in files if is_test_file(p)]
    python_files = [p for p in files if p.suffix.lower() == ".py"]

    large_files: list[tuple[int, Path]] = []
    large_test_files: list[tuple[int, Path]] = []
    dangerous_hits: defaultdict[str, list[str]] = defaultdict(list)
    env_usage: defaultdict[str, set[Path]] = defaultdict(set)
    broad_excepts: list[str] = []
    test_network_hits: list[str] = []
    test_top_level_network_hits: list[str] = []
    top_level_side_effects: list[str] = []
    entrypoints: list[str] = []
    duplicate_hashes: defaultdict[str, list[Path]] = defaultdict(list)

    for path in files:
        text = safe_read(path)
        if not text:
            continue
        suffix = path.suffix.lower()
        rel_path = rel(path, base)
        lines = line_count(text)

        threshold = MONOLITH_THRESHOLDS.get(suffix)
        if threshold and lines >= threshold:
            target = large_test_files if is_test_file(path) else large_files
            target.append((lines, path))

        if suffix in CODE_EXTENSIONS and suffix != ".py":
            for label, pattern in DANGEROUS_PATTERNS.items():
                if pattern.search(text):
                    dangerous_hits[label].append(rel_path)

        if suffix in CODE_EXTENSIONS:
            for env_match in ENV_VAR_PATTERN.findall(text) + ENV_BRACKET_PATTERN.findall(text):
                env_usage[env_match].add(path)

        if suffix in CODE_EXTENSIONS and (
            ENTRYPOINT_PATTERN.search(text) or "app.run(" in text or "uvicorn.run(" in text
        ):
            entrypoints.append(rel_path)

        normalized = normalize_for_hash(text, suffix)
        if len(normalized.splitlines()) >= 20 and suffix in CODE_EXTENSIONS:
            digest = hashlib.sha1(normalized.encode("utf-8")).hexdigest()
            duplicate_hashes[digest].append(path)

        if suffix == ".py":
            ast_results = analyze_python_ast(text)
            broad_count = len(ast_results["broad_exception_handlers"])
            if broad_count:
                broad_excepts.append(f"`{rel_path}`: {broad_count} broad catch block(s)")
            for _lineno, label in ast_results["dangerous_patterns"]:
                dangerous_hits[label].append(rel_path)
            for lineno, name in ast_results["top_level_calls"]:
                top_level_side_effects.append(f"`{rel_path}:{lineno}` top-level call to `{name}`")
            if is_test_file(path):
                for lineno, name in ast_results["top_level_network_calls"]:
                    test_top_level_network_hits.append(
                        f"`{rel_path}:{lineno}` top-level network call to `{name}`"
                    )

        if is_test_file(path) and NETWORK_PATTERN.search(text):
            test_network_hits.append(f"`{rel_path}` uses network client APIs")

    duplicate_groups = [
        sorted(group) for group in duplicate_hashes.values() if len(group) > 1
    ]
    duplicate_group_lines = [
        ", ".join(f"`{rel(p, base)}`" for p in group)
        for group in duplicate_groups
    ]

    config_scatter = []
    for env_name, paths in sorted(env_usage.items()):
        if len(paths) >= 3:
            shown = ", ".join(f"`{rel(p, base)}`" for p in sorted(paths)[:4])
            extra = "" if len(paths) <= 4 else f" and {len(paths) - 4} more"
            config_scatter.append(
                f"`{env_name}` is read in {len(paths)} files: {shown}{extra}"
            )

    large_files.sort(reverse=True, key=lambda item: item[0])
    large_test_files.sort(reverse=True, key=lambda item: item[0])

    severity_counts = Counter()
    # Scanner matches are leads, not confirmed reachability or exploitability.
    # Do not auto-assign Critical without manual runtime confirmation.
    if dangerous_hits:
        severity_counts["high"] += 1
    if any(lines >= 2000 for lines, _ in large_files):
        severity_counts["high"] += 1
    if broad_excepts:
        severity_counts["high"] += 1
    if config_scatter:
        severity_counts["high"] += 1
    if test_top_level_network_hits:
        severity_counts["high"] += 1
    if test_network_hits:
        severity_counts["medium"] += 1
    if duplicate_group_lines:
        severity_counts["medium"] += 1
    if len(entrypoints) >= 4:
        severity_counts["medium"] += 1
    if top_level_side_effects:
        severity_counts["medium"] += 1
    if test_files and code_files and len(test_files) / max(len(code_files), 1) < 0.12:
        severity_counts["medium"] += 1

    print("# AI Code Audit Scan")
    print("")
    print(f"Target roots: {', '.join(str(p) for p in roots)}")
    print(f"Scan scope: {'Git tracked files only' if args.tracked else 'filesystem with generated/mirror exclusions'}")
    print(f"Scanned files: {len(files)} text-like files, {len(code_files)} code files, {len(test_files)} test files")

    print_section("Summary")
    summary = []
    if dangerous_hits:
        summary.append("Dangerous runtime or execution patterns found")
    if large_files:
        summary.append(f"{len(large_files)} oversized production source/template files")
    if large_test_files:
        summary.append(f"{len(large_test_files)} oversized test files (reported separately)")
    if broad_excepts:
        summary.append(f"{len(broad_excepts)} files with broad exception swallowing")
    if config_scatter:
        summary.append(f"{len(config_scatter)} env/config scatter signals")
    if duplicate_group_lines:
        summary.append(f"{len(duplicate_group_lines)} exact duplicate file groups")
    if test_network_hits:
        summary.append(f"{len(test_network_hits)} tests or smoke files touching network clients")
    if top_level_side_effects:
        summary.append(f"{len(top_level_side_effects)} top-level side-effect call sites")
    if not summary:
        summary.append("No high-signal heuristics fired; continue with targeted review if the repo still feels suspicious")
    print_bullets(summary)

    if dangerous_hits:
        print_section("Production Safety Leads")
        label_map = {
            "flask_debug_true": "Flask debug mode",
            "listen_all_interfaces": "All-interface bind (verify container/runtime intent)",
            "eval": "eval() usage",
            "exec": "exec() usage",
            "pickle_loads": "pickle load usage",
            "yaml_load": "yaml.load() usage (verify a safe Loader)",
            "shell_true": "shell=True usage",
            "os_system": "os.system() usage",
        }
        bullets = []
        for label, paths in sorted(dangerous_hits.items()):
            bullets.append(f"{label_map[label]} in {', '.join(f'`{p}`' for p in sorted(set(paths))[:6])}")
        print_bullets(bullets)

    if large_files:
        print_section("Production Size Signals")
        bullets = [f"`{rel(path, base)}`: {lines} lines" for lines, path in large_files[:10]]
        print_bullets(bullets)

    if large_test_files:
        print_section("Large Test Files")
        bullets = [
            f"`{rel(path, base)}`: {lines} lines"
            for lines, path in large_test_files[:10]
        ]
        print_bullets(bullets)

    if broad_excepts:
        print_section("Error Swallowing")
        print_bullets(broad_excepts, limit=12)

    if config_scatter:
        print_section("Config Scatter")
        print_bullets(config_scatter, limit=12)

    if duplicate_group_lines:
        print_section("Duplicate Modules")
        print_bullets(duplicate_group_lines, limit=10)

    if top_level_side_effects:
        print_section("Top-Level Side Effects")
        print_bullets(top_level_side_effects, limit=12)

    if test_network_hits or test_top_level_network_hits:
        print_section("Test Integrity Risks")
        merged = list(dict.fromkeys(test_top_level_network_hits + test_network_hits))
        print_bullets(merged, limit=15)

    if len(entrypoints) >= 4:
        print_section("Entrypoint Sprawl")
        print_bullets([f"`{p}`" for p in sorted(entrypoints)], limit=12)

    if test_files and code_files and len(test_files) / max(len(code_files), 1) < 0.12:
        print_section("Coverage Heuristic")
        print(f"- Test-to-code file ratio is {len(test_files)}/{len(code_files)} ({len(test_files) / max(len(code_files), 1):.1%}), which is low for fast-moving generated code")

    print_section("Suggested Repair Plan")
    plan = []
    if dangerous_hits:
        plan.append("Confirm production reachability and runtime intent for each safety lead; remove unsafe debug or execution defaults, verify loaders/auth/signatures, and retain container binds only when deployment topology requires them")
    if broad_excepts:
        plan.append("Classify broad catch blocks: keep only resilience-critical catches, add context-rich logging, and narrow or re-raise the rest")
    if config_scatter:
        plan.append("Centralize config and env access behind one module, then delete repeated literals and derived lookup copies")
    if large_files:
        plan.append("Inspect the largest production files for mixed responsibilities, churn, and review conflicts; split only confirmed monoliths, preserving behavior with characterization tests first because line count alone is not proof")
    if large_test_files:
        plan.append("Review large test files for reusable fixtures and contract-focused suites, but do not classify or split them as production monoliths solely by line count")
    if duplicate_group_lines:
        plan.append("Choose a canonical implementation for duplicate modules, migrate callers, then remove or quarantine the shadow paths")
    if test_network_hits or test_top_level_network_hits:
        plan.append("Separate real smoke checks from automated tests, then mock or stub external services for repeatable rule-level coverage")
    if top_level_side_effects:
        plan.append("Move top-level side effects behind explicit entrypoints or factories so imports stay safe and predictable")
    if len(entrypoints) >= 4:
        plan.append("Define the blessed start paths, document them, and deprecate overlapping launch mechanisms")
    if not plan:
        plan.append("Do a targeted manual pass on business rules, data contracts, and dependency verification because the cheap heuristics did not surface a clear hotspot")
    print_bullets(plan)

    print_section("Severity Estimate")
    if severity_counts:
        print_bullets([f"{level.title()}: {count}" for level, count in severity_counts.items()])
    else:
        print("- No high-signal categories fired")

    return 0


if __name__ == "__main__":
    sys.exit(main())
