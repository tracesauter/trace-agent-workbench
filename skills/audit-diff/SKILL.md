---
name: audit-diff
description: Audit the current git diff against an Agent Workbench task spec and decide accept, prune, or reject.
---

First resolve which task is active: read the task id from `.agent-workbench/ACTIVE_TASK`,
then read `.agent-workbench/tasks/<that-id>.yaml` as the spec to audit against. If
`.agent-workbench/ACTIVE_TASK` is missing or the named file does not exist, ask the user
which task to audit before continuing — do not guess.

Run or inspect:
- git status
- git diff --stat
- git diff
- output of `.agent-workbench/scripts/check_bloat.py` if available

Return:
- Verdict: accept / accept after pruning / reject and reprompt
- Hard constraint violations
- Soft design concerns
- Verification gaps
- Recommended corrective prompt

Be strict about the task's mode.
For research-script mode, optimize for human cognitive ownership.
For production mode, optimize for durable maintainability and test coverage.