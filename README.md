# Agent Workbench Starter

Agent Workbench (`aw`) is a tiny repo-local control layer for working with coding agents without losing ownership of the codebase. It is inspired by the issues I've had with unnecessary codebase bloat in agent-based workflows, and is designed to keep codebases clean and help the human retain control around the development of the codebase and context around what the codebase does and how it is implemented. This is designed to enhance my own productivity for my personal use - it is not a commercial app. I borrowed heavily from Matt Pocock and Keith Alperin/Helium Foot's setups found at
* https://github.com/mattpocock/skills/tree/main
* https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me/SKILL.md
* https://github.com/heliumfoot/ripley

It creates:

- `AGENTS.md` for Codex and other agents that read AGENTS.md.
- `CLAUDE.md` for Claude Code.
- `CONTEXT.md` as a glossary and durable mental model file.
- `.agent-workbench/` for task specs, prompt packs, audits, scripts, and reports.
- `.claude/skills/` and `.agents/skills/` so the same workflow skills are available to Claude Code and Codex.
- A `Stop` auto-audit hook in `.claude/settings.json` and `.codex/hooks.json` that runs the bloat check automatically when a task is active (see [Automatic audit](#automatic-audit)).

The workflow is:

```text
specify -> grill -> prompt -> implement with agent -> audit -> prune/accept -> update context
```

## Install `aw`

From this directory:

```bash
chmod +x bin/aw install.sh
./install.sh
```

If `aw` is not found afterward, add this to your shell config:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Then restart your terminal or run:

```bash
source ~/.zshrc  # or ~/.bashrc
```

Verify:

```bash
which aw
aw --help
```

## Use inside a repo

```bash
cd /path/to/your/repo
aw init --kind data-science
aw task new --mode research-script --title "Add turnover checks to portfolio optimizer"
# The new task becomes the active task automatically.
aw task prompt 2026-...-add-turnover-checks-to-portfolio-optimizer --agent codex
# Give the generated prompt to Codex or Claude Code.
# After the agent changes files, audit the active task:
aw audit
# Or audit a specific task as a one-off:
aw audit 2026-...-add-turnover-checks-to-portfolio-optimizer
```

### Modes and task templates

`aw task new --mode <mode>` picks a template tuned to that mode:

- `research-script` — compact analytical/math code; one script; tight LOC and file budgets.
- `prototype` — throwaway code that answers one question, then gets deleted or absorbed.
- `production` — durable code with acceptance criteria, a files-to-touch plan, and required checks.
- `comprehension` — understand a repo without editing source; outputs a map, learning path, and questions.

### The active task

`aw` tracks one active task in `.agent-workbench/ACTIVE_TASK` (local, gitignored). `aw task new`
sets it; `aw task activate <task-id>` switches it. `aw audit` with no argument audits the active
task, and the auto-audit hook uses it too.

### Automatic audit

`aw init` installs a `Stop` hook for both agents (`.claude/settings.json` and `.codex/hooks.json`)
that runs the bloat check via `.agent-workbench/scripts/aw_hook.py` when the agent finishes. It only
acts when a task is active **and** the working tree has changes, and it never blocks twice in a row,
so it stays quiet outside the intended moment. On hard violations it asks the agent to prune before
finishing. Set `agent_policy.block_on_bloat: false` in `.agent-workbench/project.yaml` for
advisory-only (it prints the verdict but never blocks). You can always audit manually with `aw audit`
or the `/audit-diff` skill.

> Codex honors project-local hooks only for **trusted** projects. In an untrusted project, run
> `aw audit` (or `/audit-diff`) manually instead.

## Claude Code

Open Claude Code in the repo:

```bash
claude
```

Project skills are available as slash commands, for example:

```text
/grill-task
/audit-diff
/map-codebase
/trace-flow
```

## Codex

Open Codex in the repo:

```bash
codex
```

Codex reads `AGENTS.md` and discovers skills in `.agents/skills/`. You can explicitly mention a skill from the skill picker or by using the skill name in your prompt, depending on your Codex interface.

## What to commit

Generally commit:

```text
AGENTS.md
CLAUDE.md
CONTEXT.md
.agent-workbench/project.yaml
.agent-workbench/modes.yaml
.agent-workbench/scripts/check_bloat.py
.agent-workbench/scripts/aw_hook.py
.claude/skills/
.claude/settings.json
.agents/skills/
.codex/hooks.json
docs/adr/
```

Usually do not commit generated artifacts unless they become useful documentation:

```text
.agent-workbench/context_packs/
.agent-workbench/audits/
.agent-workbench/maps/
.agent-workbench/reports/
.agent-workbench/scratch/
```
