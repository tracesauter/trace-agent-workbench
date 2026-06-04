---
name: grill-task
description: Stress-test an Agent Workbench task before implementation. Use when a task is vague, risky, or about to be given to a coding agent.
---

Interview the user until the task has a clear shape contract.

First resolve which task is active: read the task id from `.agent-workbench/ACTIVE_TASK`,
then operate on `.agent-workbench/tasks/<that-id>.yaml`. That single file is the one you
read and update throughout this skill. If `.agent-workbench/ACTIVE_TASK` is missing or the
named file does not exist, ask the user which task to grill before continuing — do not guess.

Read:
- `.agent-workbench/project.yaml`
- `.agent-workbench/modes.yaml`
- the active task YAML (resolved above)
- `CONTEXT.md` if it exists

Ask one question at a time.

For each question:
- explain why it matters
- recommend a default answer
- update the resolved active task file (`.agent-workbench/tasks/<id>.yaml`) when the user answers

Do not ask questions that can be answered by reading the codebase.
Explore the codebase instead.

The task is ready only when it has:
- goal
- mode
- allowed files
- forbidden changes
- verification checks
- stop conditions
- expected final explanation