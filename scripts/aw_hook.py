#!/usr/bin/env python3
"""Agent Workbench Stop hook (shared by Claude Code and Codex).

Both tools call this on the `Stop` lifecycle event with one JSON object on
stdin and use the same blocking contract: exit code 2 with a reason on stderr
blocks the stop and feeds the reason back to the agent.

This hook only acts in intended circumstances:
- a workbench task is active (`.agent-workbench/ACTIVE_TASK` exists), and
- the git working tree has changes.
Otherwise it exits 0 silently. It never blocks twice in a row (it honors
`stop_hook_active`), so it cannot create a loop.

On hard bloat violations it exits 2 (blocking) by default. Set
`agent_policy.block_on_bloat: false` in `.agent-workbench/project.yaml` to make
it advisory-only (prints the verdict, never blocks).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AW = REPO / ".agent-workbench"
CHECK = Path(__file__).resolve().parent / "check_bloat.py"


def read_event() -> dict:
    try:
        raw = sys.stdin.read()
        return json.loads(raw) if raw.strip() else {}
    except Exception:
        return {}


def block_on_bloat() -> bool:
    """Read agent_policy.block_on_bloat from project.yaml; default True."""
    project = AW / "project.yaml"
    try:
        for line in project.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith("block_on_bloat:"):
                value = stripped.split(":", 1)[1].strip().lower()
                return value not in {"false", "no", "0", "off"}
    except OSError:
        pass
    return True


def tree_is_dirty() -> bool:
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=REPO,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        return bool(out.stdout.strip())
    except OSError:
        return False


def main() -> int:
    event = read_event()
    # Never block twice in a row -> no loops.
    if event.get("stop_hook_active"):
        return 0

    active = AW / "ACTIVE_TASK"
    if not active.exists():
        return 0
    task_id = active.read_text(encoding="utf-8").strip()
    if not task_id:
        return 0
    task_path = AW / "tasks" / f"{task_id}.yaml"
    if not task_path.exists():
        return 0
    if not CHECK.exists():
        return 0
    if not tree_is_dirty():
        return 0

    result = subprocess.run(
        [sys.executable, str(CHECK), "--task", str(task_path), "--format", "markdown", "--cwd", str(REPO)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    report = result.stdout.strip()
    hard_violations = result.returncode == 1

    if hard_violations and block_on_bloat():
        sys.stderr.write(
            "Agent Workbench bloat check found HARD violations for active task "
            f"'{task_id}'. Prune the diff to satisfy the task contract before finishing.\n\n"
            + report
            + "\n"
        )
        return 2

    # Advisory: surface the verdict without blocking.
    sys.stderr.write(f"Agent Workbench bloat check (advisory) for active task '{task_id}':\n\n{report}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
