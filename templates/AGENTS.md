# Agent Workbench Instructions

This repo uses Agent Workbench.

Before changing code:
1. Read `.agent-workbench/project.yaml`.
2. Read the active task file in `.agent-workbench/tasks/`.
3. Follow the task's mode rules.
4. Do not exceed allowed files, new file count, line budget, or forbidden patterns.
5. If the task shape seems wrong, stop and explain rather than expanding scope silently.

Modes:
- `research-script`: compact analytical code; prefer one script; no CLI/package scaffolding unless approved.
- `prototype`: throwaway code that answers a question; one command to run; delete or absorb.
- `production`: durable product code; tests/build/checks required.
- `comprehension`: no code changes; produce maps/explanations only.

After changing code:
1. Summarize the diff.
2. List verification performed.
3. List any assumptions.
4. Say whether any task constraints were violated.