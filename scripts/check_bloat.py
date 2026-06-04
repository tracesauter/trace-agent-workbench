#!/usr/bin/env python3
"""Check an uncommitted git diff against an Agent Workbench task file.

This script intentionally uses only the Python standard library. It supports a
small YAML subset used by the Agent Workbench task templates. If PyYAML is
installed, it will use that; otherwise it falls back to a simple parser.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

CONTROL_PATH_PREFIXES = (
    ".agent-workbench/",
    ".agents/",
    ".claude/",
    ".codex/",
    "docs/adr/",
)
CONTROL_FILES = {"AGENTS.md", "CLAUDE.md", "CLAUDE.local.md", "CONTEXT.md"}

DEPENDENCY_FILES = {
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    "setup.py",
    "setup.cfg",
    "Pipfile",
    "Pipfile.lock",
    "poetry.lock",
    "uv.lock",
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
}

DEFAULT_FORBIDDEN_BY_MODE = {
    "research-script": [
        "argparse",
        "click",
        "typer",
        "pydantic",
        "hydra",
        "pytest",
        "unittest",
        "FastAPI",
        "flask",
        "Django",
    ],
    "prototype": ["pydantic", "hydra", "FastAPI", "Django"],
    "comprehension": [],
    "production": [],
}

TEST_PATH_RE = re.compile(r"(^|/)(tests?|specs?)(/|$)|test_[^/]+\.py$|[^/]+_test\.(js|ts|tsx)$")


def run_git(args: list[str], cwd: Path) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
        return result.stdout
    except subprocess.CalledProcessError as exc:
        print(exc.stderr.strip(), file=sys.stderr)
        raise SystemExit(exc.returncode)


def inside_git_repo(cwd: Path) -> bool:
    try:
        subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=cwd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        return True
    except subprocess.CalledProcessError:
        return False


def has_head(cwd: Path) -> bool:
    try:
        subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=cwd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        return True
    except subprocess.CalledProcessError:
        return False


def parse_scalar(raw: str) -> Any:
    raw = raw.strip()
    if raw in {"true", "True"}:
        return True
    if raw in {"false", "False"}:
        return False
    if raw in {"null", "None", ""}:
        return None
    if raw == "[]":
        return []
    if raw == "{}":
        return {}
    if raw.startswith('"') and raw.endswith('"'):
        return raw[1:-1]
    if raw.startswith("'") and raw.endswith("'"):
        return raw[1:-1]
    try:
        return int(raw)
    except ValueError:
        pass
    return raw


def fallback_yaml_subset(text: str) -> dict[str, Any]:
    """Parse the small top-level YAML subset used by AW task files.

    Supports:
    - top-level `key: value`
    - top-level lists:
        key:
          - item
    - one nested mapping level for desired_shape-like sections:
        desired_shape:
          max_total_loc: 300
    """
    data: dict[str, Any] = {}
    current_key: str | None = None
    nested_key: str | None = None

    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        i += 1
        if not stripped or stripped.startswith("#"):
            continue
        if not line.startswith(" ") and ":" in line:
            key, raw = line.split(":", 1)
            key = key.strip()
            raw = raw.strip()
            current_key = key
            nested_key = None
            if raw in {">", "|"}:
                block: list[str] = []
                while i < len(lines) and (lines[i].startswith("  ") or not lines[i].strip()):
                    block.append(lines[i][2:] if lines[i].startswith("  ") else lines[i])
                    i += 1
                data[key] = "\n".join(block).strip()
            elif raw:
                data[key] = parse_scalar(raw)
            else:
                # Peek to decide list vs nested dict.
                j = i
                while j < len(lines) and not lines[j].strip():
                    j += 1
                if j < len(lines) and lines[j].lstrip().startswith("- "):
                    data[key] = []
                else:
                    data[key] = {}
            continue
        if current_key and line.startswith("  - "):
            if not isinstance(data.get(current_key), list):
                data[current_key] = []
            data[current_key].append(parse_scalar(line.strip()[2:]))
            continue
        if current_key and line.startswith("  ") and ":" in line:
            nested, raw = line.strip().split(":", 1)
            nested = nested.strip()
            raw = raw.strip()
            if not isinstance(data.get(current_key), dict):
                data[current_key] = {}
            data[current_key][nested] = parse_scalar(raw)
            nested_key = nested
            continue
    return data


def load_task(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(text)
        return loaded or {}
    except Exception:
        return fallback_yaml_subset(text)


def normalize_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(x) for x in value if x is not None]
    if isinstance(value, str):
        return [value]
    return []


def collect_changes(cwd: Path) -> dict[str, Any]:
    status_lines = run_git(["status", "--short"], cwd).splitlines()
    changed: set[str] = set()
    added: set[str] = set()
    deleted: set[str] = set()
    renamed: set[str] = set()
    untracked: set[str] = set()

    for line in status_lines:
        if not line:
            continue
        code = line[:2]
        path_part = line[3:]
        if " -> " in path_part:
            old, new = path_part.split(" -> ", 1)
            path = new
            renamed.add(path)
        else:
            path = path_part
        if code == "??":
            # Expand untracked directories with git ls-files below; do not add the directory placeholder.
            continue
        changed.add(path)
        if "A" in code:
            added.add(path)
        if "D" in code:
            deleted.add(path)

    for path in run_git(["ls-files", "--others", "--exclude-standard"], cwd).splitlines():
        if path:
            changed.add(path)
            untracked.add(path)
            added.add(path)

    if has_head(cwd):
        numstat = run_git(["diff", "HEAD", "--numstat"], cwd).splitlines()
    else:
        numstat = run_git(["diff", "--numstat"], cwd).splitlines() + run_git(["diff", "--cached", "--numstat"], cwd).splitlines()
    added_lines = 0
    deleted_lines = 0
    source_added_lines = 0
    source_deleted_lines = 0
    for line in numstat:
        parts = line.split("\t")
        if len(parts) >= 3:
            a, d = parts[0], parts[1]
            rel = parts[2]
            if a.isdigit():
                added_lines += int(a)
                if not is_control_file(rel):
                    source_added_lines += int(a)
            if d.isdigit():
                deleted_lines += int(d)
                if not is_control_file(rel):
                    source_deleted_lines += int(d)

    # Untracked files are not included in git diff output. Count them as added lines.
    for rel in untracked:
        path = cwd / rel
        if path.is_file():
            loc = count_lines(path)
            added_lines += loc
            if not is_control_file(rel):
                source_added_lines += loc

    return {
        "status_lines": status_lines,
        "changed_files": sorted(changed),
        "added_files": sorted(added),
        "deleted_files": sorted(deleted),
        "renamed_files": sorted(renamed),
        "untracked_files": sorted(untracked),
        "added_lines": added_lines,
        "deleted_lines": deleted_lines,
        "line_delta": added_lines - deleted_lines,
        "source_added_lines": source_added_lines,
        "source_deleted_lines": source_deleted_lines,
        "source_line_delta": source_added_lines - source_deleted_lines,
    }



def is_control_file(rel: str) -> bool:
    return rel in CONTROL_FILES or rel.startswith(CONTROL_PATH_PREFIXES)

def read_file_safely(path: Path) -> str:
    try:
        if path.is_dir():
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def count_lines(path: Path) -> int:
    text = read_file_safely(path)
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def compile_forbidden(patterns: list[str]) -> list[tuple[str, "re.Pattern[str]"]]:
    """Compile forbidden patterns into whole-word, case-insensitive regexes.

    A literal substring match was both too loose and too strict: `click` matched
    `clicked`/`onClick`, while `Django` never matched real code `import django`.
    We anchor with `\\b` only on a side whose edge char is a word char, so patterns
    with non-word edges (e.g. `.env`, `C++`) still compile to something matchable.
    """
    compiled: list[tuple[str, "re.Pattern[str]"]] = []
    for pat in patterns:
        pat = str(pat).strip()
        if not pat:
            continue
        left = r"\b" if (pat[0].isalnum() or pat[0] == "_") else ""
        right = r"\b" if (pat[-1].isalnum() or pat[-1] == "_") else ""
        compiled.append((pat, re.compile(left + re.escape(pat) + right, re.IGNORECASE)))
    return compiled


def find_forbidden_patterns(cwd: Path, files: list[str], patterns: list[str]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    compiled = compile_forbidden(patterns)
    if not compiled:
        return findings
    for rel in files:
        path = cwd / rel
        text = read_file_safely(path)
        if not text:
            continue
        for pat, regex in compiled:
            if regex.search(text):
                findings.append({"file": rel, "pattern": pat})
    return findings


def analyze(task: dict[str, Any], cwd: Path) -> dict[str, Any]:
    mode = str(task.get("mode") or "").strip()
    desired_shape = task.get("desired_shape") or {}
    if not isinstance(desired_shape, dict):
        desired_shape = {}

    def pick(key: str) -> Any:
        # Explicit None checks so a legitimate 0 (e.g. max_new_files: 0) is not dropped.
        top = task.get(key)
        if top is not None:
            return top
        return desired_shape.get(key)

    max_changed_files = pick("max_changed_files")
    max_new_files = pick("max_new_files")
    max_total_loc = pick("max_total_loc")

    allowed_files = normalize_list(task.get("allowed_files"))
    forbidden = normalize_list(task.get("forbidden"))
    forbidden.extend(DEFAULT_FORBIDDEN_BY_MODE.get(mode, []))
    forbidden = sorted(set(x for x in forbidden if x and x != "TODO"))

    changes = collect_changes(cwd)
    changed_files: list[str] = changes["changed_files"]
    added_files: list[str] = changes["added_files"]
    control_files = [f for f in changed_files if is_control_file(f)]
    source_changed_files = [f for f in changed_files if not is_control_file(f)]
    source_added_files = [f for f in added_files if not is_control_file(f)]

    hard: list[str] = []
    soft: list[str] = []

    if control_files:
        soft.append("workbench/control files changed and were excluded from source bloat limits: " + ", ".join(control_files[:8]) + (" ..." if len(control_files) > 8 else ""))

    if mode == "comprehension" and source_changed_files:
        hard.append("comprehension mode forbids source/code changes")

    if isinstance(max_changed_files, int) and len(source_changed_files) > max_changed_files:
        hard.append(f"changed source file count {len(source_changed_files)} exceeds max_changed_files={max_changed_files}")

    if isinstance(max_new_files, int) and len(source_added_files) > max_new_files:
        hard.append(f"new source file count {len(source_added_files)} exceeds max_new_files={max_new_files}")

    if allowed_files:
        allowed = set(allowed_files)
        unexpected = [f for f in source_changed_files if f not in allowed and f not in {"TODO", "TODO.py"}]
    else:
        unexpected = []
    if unexpected:
        hard.append("changed source files outside allowed_files: " + ", ".join(unexpected))

    dependency_changes = [f for f in source_changed_files if Path(f).name in DEPENDENCY_FILES]
    if dependency_changes and mode in {"research-script", "prototype"}:
        hard.append("dependency/config files changed in compact mode: " + ", ".join(dependency_changes))
    elif dependency_changes:
        soft.append("dependency/config files changed: " + ", ".join(dependency_changes))

    test_files = [f for f in source_changed_files if TEST_PATH_RE.search(f)]
    if test_files and mode in {"research-script", "prototype"} and "tests directory" in forbidden:
        hard.append("test files added/changed despite compact-mode test constraint: " + ", ".join(test_files))

    forbidden_findings = find_forbidden_patterns(cwd, source_changed_files, forbidden)
    if forbidden_findings:
        compact = sorted({f"{x['pattern']} in {x['file']}" for x in forbidden_findings})
        hard.append("forbidden patterns found: " + "; ".join(compact))

    loc_report: dict[str, int] = {}
    real_allowed = [r for r in allowed_files if r and r not in {"TODO", "TODO.py"}]
    if isinstance(max_total_loc, int):
        if real_allowed:
            # Budget bound to specific files: measure their full size.
            for rel in real_allowed:
                loc_report[rel] = count_lines(cwd / rel)
            total_loc = sum(loc_report.values())
            if total_loc > max_total_loc:
                hard.append(f"allowed file LOC total {total_loc} exceeds max_total_loc={max_total_loc}")
        else:
            # No concrete allowed_files yet: fall back to the changed-source size so the
            # budget is never a silent no-op, and warn that it is not bound to files.
            for rel in source_changed_files:
                loc_report[rel] = count_lines(cwd / rel)
            total_loc = sum(loc_report.values())
            if total_loc > max_total_loc:
                hard.append(f"changed source LOC total {total_loc} exceeds max_total_loc={max_total_loc}")
            soft.append("max_total_loc is set but allowed_files is empty/placeholder; budget is measured against all changed source instead of specific files")

    if len(source_changed_files) > 5 and mode in {"research-script", "prototype"}:
        soft.append("many files changed for compact mode; consider pruning even if within explicit limits")

    verdict = "accept"
    if hard:
        verdict = "reject_or_prune"
    elif soft:
        verdict = "accept_with_caution"

    return {
        "task_id": task.get("id"),
        "mode": mode,
        "verdict": verdict,
        "hard_violations": hard,
        "soft_concerns": soft,
        "allowed_files": allowed_files,
        "forbidden": forbidden,
        "changes": changes,
        "source_changed_files": source_changed_files,
        "source_added_files": source_added_files,
        "control_files": control_files,
        "loc_report": loc_report,
    }


def render_markdown(report: dict[str, Any]) -> str:
    changes = report["changes"]
    lines: list[str] = []
    lines.append(f"# Bloat Check: {report.get('task_id') or 'unknown task'}")
    lines.append("")
    lines.append(f"Mode: `{report.get('mode') or 'unknown'}`")
    lines.append(f"Verdict basis: `{report['verdict']}`")
    lines.append("")
    lines.append("## Diff facts")
    lines.append("")
    lines.append(f"- Changed files total: {len(changes['changed_files'])}")
    lines.append(f"- Changed source files: {len(report['source_changed_files'])}")
    lines.append(f"- New/untracked files total: {len(changes['added_files'])}")
    lines.append(f"- New source files: {len(report['source_added_files'])}")
    lines.append(f"- Source added lines: {changes['source_added_lines']}")
    lines.append(f"- Source deleted lines: {changes['source_deleted_lines']}")
    lines.append(f"- Source net line delta: {changes['source_line_delta']}")
    if (
        changes["added_lines"] != changes["source_added_lines"]
        or changes["deleted_lines"] != changes["source_deleted_lines"]
    ):
        lines.append(f"- Total added lines (including control/workbench): {changes['added_lines']}")
        lines.append(f"- Total deleted lines (including control/workbench): {changes['deleted_lines']}")
        lines.append(f"- Total net line delta (including control/workbench): {changes['line_delta']}")
    if report["source_changed_files"]:
        lines.append("- Source files:")
        for f in report["source_changed_files"]:
            lines.append(f"  - `{f}`")
    if report["control_files"]:
        lines.append("- Control/workbench files excluded from source limits:")
        for f in report["control_files"][:12]:
            lines.append(f"  - `{f}`")
        if len(report["control_files"]) > 12:
            lines.append(f"  - ... {len(report['control_files']) - 12} more")
    lines.append("")
    lines.append("## Hard violations")
    lines.append("")
    if report["hard_violations"]:
        for item in report["hard_violations"]:
            lines.append(f"- {item}")
    else:
        lines.append("- None detected.")
    lines.append("")
    lines.append("## Soft concerns")
    lines.append("")
    if report["soft_concerns"]:
        for item in report["soft_concerns"]:
            lines.append(f"- {item}")
    else:
        lines.append("- None detected.")
    if report["loc_report"]:
        lines.append("")
        lines.append("## LOC report")
        lines.append("")
        for f, loc in report["loc_report"].items():
            lines.append(f"- `{f}`: {loc} lines")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a git diff against an Agent Workbench task file.")
    parser.add_argument("--task", required=True, help="Path to task YAML file")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    parser.add_argument("--cwd", default=".", help="Repository root or working directory")
    args = parser.parse_args(argv)

    cwd = Path(args.cwd).resolve()
    if not inside_git_repo(cwd):
        print(f"Not inside a git repository: {cwd}", file=sys.stderr)
        return 2

    task_path = Path(args.task)
    if not task_path.is_absolute():
        task_path = cwd / task_path
    if not task_path.exists():
        print(f"Task file not found: {task_path}", file=sys.stderr)
        return 2

    task = load_task(task_path)
    report = analyze(task, cwd)

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report))
    return 1 if report["hard_violations"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
