# Agent Workbench — Usage & Quick Start

A hands-on guide to installing and using `aw`. For the high-level "what is this and why",
see [README.md](README.md). This file is the reference you keep open while working.

There are two distinct things in this project, and it helps to keep them separate:

- **`aw`** — a command-line tool you run **in your terminal**. It scaffolds files, creates
  task specs, generates context packs, and audits diffs.
- **Skills** (`grill-task`, `audit-diff`, `map-codebase`, …) — these are **agent** skills
  that run **inside a Claude Code or Codex session**, not in your terminal. `aw` only
  *deploys* them; it never runs them. See [Skills](#skills--how-to-invoke-them) below.

This agent workbench is inspired by the issues I've had with unnecessary codebase bloat in agent-based workflows, and is designed to keep codebases clean and help the human retain control around the development of the codebase and context around what the codebase does and how it is implemented. This is designed to enhance my own productivity for my personal use - it is not a commercial app. I borrowed heavily from Matt Pocock and Keith Alperin/Helium Foot's setups found at
* https://github.com/mattpocock/skills/tree/main
* https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me/SKILL.md
* https://github.com/heliumfoot/ripley

---

## 1. Get `aw` on your PATH

From the root of this repo:

```bash
chmod +x bin/aw install.sh
./install.sh
```

`install.sh` symlinks `bin/aw` into `~/.local/bin/aw`, so the `aw` command becomes available
anywhere. If `~/.local/bin` is not already on your `PATH`, the installer tells you. Add this
line to your shell config and reload:

```bash
# zsh (default on modern macOS) -> ~/.zshrc
# bash                          -> ~/.bashrc
export PATH="$HOME/.local/bin:$PATH"
```

```bash
source ~/.zshrc   # or: source ~/.bashrc
```

Verify the install:

```bash
which aw          # -> /Users/<you>/.local/bin/aw
aw --help
aw doctor         # prints paths, PATH status, git/python availability
```

If something looks off, `aw doctor` is the first thing to check. If you ever move the repo
or the symlink breaks, re-create it with `aw link` (a manual equivalent of what
`install.sh` does).

---

## 2. Command reference

All commands are run in your terminal. Most commands act on the **current working
directory**, so `cd` into your target repo first.

### `aw doctor`
Show installation/debug info: the resolved `aw` script path, the starter root, current
directory, whether `~/.local/bin` is on `PATH`, and whether `git`/`python` are available.
No flags.

### `aw link`
Symlink the `aw` script into `~/.local/bin`. Use this if you skipped `install.sh` or the
symlink broke. Prints the `export PATH=...` hint if needed. No flags.

### `aw init`
Scaffold Agent Workbench into the current repo: creates `AGENTS.md`, `CLAUDE.md`,
`CONTEXT.md`, the `.agent-workbench/` tree (tasks, context packs, audits, maps, reports,
scratch, scripts), copies the skills into `.claude/skills/` and `.agents/skills/`, and
installs the auto-audit `Stop` hook into `.claude/settings.json` and `.codex/hooks.json`.
Existing files are skipped (not clobbered) unless you pass `--force`.

| Flag | Values | Default | Meaning |
|------|--------|---------|---------|
| `--kind` | `data-science`, `web-app`, `library`, `mixed` | `data-science` | Sets `kind:` in `project.yaml`, tuning defaults to your repo type. |
| `--force` | flag | off | Overwrite existing workbench files instead of skipping them. |

### `aw install-skills`
Install/update just the skills (without a full `init`). Useful to make skills available
globally, or to refresh them in a repo after the skill definitions change.

| Flag | Values | Default | Meaning |
|------|--------|---------|---------|
| `--scope` | `user`, `repo` | `repo` | `user` installs to `~/.claude/skills` and `~/.agents/skills` (available everywhere); `repo` installs into the current repo. |
| `--force` | flag | off | Overwrite existing skill copies. |

### `aw task new`
Create a task YAML in `.agent-workbench/tasks/` and set it as the **active task**. The task
id is `<today>-<slugified-title>`. Edit the generated file to fill in goal, allowed files,
budgets, and stop conditions (or run `/grill-task` inside Claude Code to do it interactively).

| Flag | Values | Default | Meaning |
|------|--------|---------|---------|
| `--mode` | `research-script`, `production`, `prototype`, `comprehension` | `research-script` | Picks the task template and the rules the auditor enforces. |
| `--title` | string | *required* | Human title; also used to build the task id. |
| `--force` | flag | off | Overwrite if a task with the same id already exists. |

Modes at a glance:
- `research-script` — compact analytical/math code; one script; tight LOC and file budgets.
- `prototype` — throwaway code that answers one question, then gets deleted or absorbed.
- `production` — durable code with acceptance criteria, a files-to-touch plan, and checks.
- `comprehension` — understand a repo **without editing source**; outputs maps and learning notes.

### `aw task activate <task>`
Switch the active task. `<task>` is a task id (e.g. `2026-06-04-add-turnover-checks`) or a
path to a task YAML. The active task is what `aw audit` and the auto-audit hook check against.

### `aw task prompt <task>`
Generate a **context pack** — a single Markdown file bundling the task spec, project
profile, mode rules, agent instructions, and your `CONTEXT.md` glossary — written to
`.agent-workbench/context_packs/`. You copy this into your agent session as the full task
contract. `<task>` is a task id or path.

| Flag | Values | Default | Meaning |
|------|--------|---------|---------|
| `--agent` | `codex`, `claude`, `generic` | `generic` | Tailors the invocation hint at the top of the pack for the target agent. |

### `aw audit [task]`
Run the deterministic bloat check on the current git diff and write a report to
`.agent-workbench/audits/`. With no argument it audits the **active task**; pass a task id
to audit a specific one. Exits `1` on hard violations (so you can gate a commit or CI on it),
`0` otherwise.

---

## Skills — how to invoke them

**Skills do not run from your terminal and are not `aw` subcommands.** They are agent
skills. `aw init` / `aw install-skills` copy the skill folders into place; you invoke them
**inside** the agent:

- **Claude Code:** run `claude` in the repo, then type the skill as a slash command, e.g.
  `/grill-task`, `/audit-diff`. Claude Code loads skills from `.claude/skills/`.
- **Codex:** run `codex` in the repo. It reads `AGENTS.md` and discovers skills in
  `.agents/skills/`; invoke a skill by naming it in your prompt or via the skill picker.

The six bundled skills:

| Skill | What it does | When to use it |
|-------|--------------|----------------|
| `grill-task` | Interviews you one question at a time to sharpen a vague task spec, then updates the task YAML (goal, allowed files, forbidden patterns, checks, stop conditions). | Before handing a task to an agent, when the task is fuzzy or risky. |
| `audit-diff` | Reviews the current git diff against the active task spec and returns a verdict — accept / accept-after-pruning / reject — plus a corrective prompt. | After the agent makes changes, to decide whether to keep them. |
| `map-codebase` | Builds a read-only, human-readable map of a whole repo: purpose, entry points, read-first files, core concepts, data/control flow, risky areas, ending in a learning path. | First time entering an unfamiliar repo. |
| `trace-flow` | Traces one named feature/command/endpoint end-to-end (read-only), quoting `file:line` at each hop, with data shapes, decision points, risks, and test questions. | When you need to deeply understand one specific code path before changing or reusing it. |
| `handoff` | Compacts the current conversation into a handoff document (saved to your OS temp dir) so a fresh agent can continue, including suggested skills. | When ending a session or switching agents mid-task. |
| `caveman` | Ultra-compressed response mode that cuts token usage while keeping technical accuracy. | When you want terse, signal-dense replies. Trigger with `/caveman` or by saying "caveman mode". |

---

## How `aw` and skills divide the work

It's easy to muddle what belongs to the `aw` command line versus what belongs to the
agent-level skills — especially for something like `grill-task`. Here's the mental model to
keep:

**`aw` is the rails and the referee. Skills are the coach.**

- **`aw` (terminal) owns the *artifacts and the enforcement*** — the things you want to be
  deterministic, file-based, and outside the agent's judgment:
  - the **task YAML** (the contract: budgets, allowed files, forbidden patterns, stop conditions),
  - the **context pack** (assembling that contract into one prompt),
  - the **audit** (`check_bloat.py` literally counts lines and files — no LLM, so it can't be
    talked out of a violation),
  - the active-task tracking and the `Stop` hook.

- **Skills (in-agent) own the *judgment*** — the work that genuinely needs an LLM and can't be
  hard-coded: interviewing you, exploring the codebase, interpreting a diff, mapping a repo.

The reason for the split: **the referee must not be the same thing as the player.** If the
audit were an LLM skill, the agent could rationalize its own bloat. Because `aw audit` is a
dumb script counting lines, it's a gate you can trust. So `aw` is deliberately "unintelligent"
— and that's the point.

### So what is `grill-task` for, and why isn't it an `aw` command?

`aw task new` does **not** grill you. It stamps out a *blank* task YAML from a template, full
of `TODO` placeholders. Filling that contract in *well* — what's the real goal? which files
are off-limits? what's the LOC budget? when should the agent stop? — is the grilling, and
that takes intelligence. You have two ways to do it:

1. **Fill the YAML yourself by hand** (full control, no agent needed), or
2. **Run `/grill-task`** and let the agent interview you one question at a time, explore the
   codebase, recommend defaults, and write your answers into that same YAML file.

Either way the **output is identical**: a filled-in task YAML on disk. `aw` then takes over
again — turns it into a context pack and, later, audits the diff against it. `grill-task` is
just an *optional intelligent assistant for filling the contract*; it's a skill rather than an
`aw` command precisely because good grilling needs an LLM, and `aw` is kept LLM-free on purpose.

### The flow in one line

> **`aw` creates the blank contract → (you or `/grill-task`) fill it in → `aw` packs it into a
> prompt → agent implements → `aw audit` (the dumb, trustworthy gate) checks the diff against
> the contract.**

`aw` is the skeleton and the scorekeeper; the skills are intelligent helpers at the two
human-judgment moments — sharpening the spec up front, and interpreting the diff after. They
are complementary; neither replaces the other.

### The "active task" — how `aw` and the skills stay in sync

`aw` only works on **one task at a time**, called the *active task*. It's just a pointer:
`aw task new` and `aw task activate <id>` write a task id into the file
`.agent-workbench/ACTIVE_TASK`. Three things read that pointer so they all operate on the
same task without you repeating yourself:

- `aw audit` (with no argument) audits the active task,
- the auto-audit `Stop` hook checks against the active task, and
- the `grill-task` and `audit-diff` skills resolve the active task from
  `.agent-workbench/ACTIVE_TASK`, then read/update `.agent-workbench/tasks/<that-id>.yaml`.

So when you run `/grill-task`, the agent looks up the active task, edits **that** YAML in
place as you answer, and your changes are saved to disk in the right file. You do **not**
have to tell it which file to touch — setting the active task with `aw` is what wires it up.

**What's expected of you as the user:**

- **Keep one task active at a time.** `aw task new` activates the task it creates; use
  `aw task activate <id>` to switch. If you're juggling several, make sure the one you intend
  to grill or audit is the active one *before* you invoke the skill.
- **If the pointer is missing or stale, the skill will ask** which task to use rather than
  guess — answer it, or fix the active task with `aw task activate <id>` and re-run.
- **Glance at the diff afterward.** A skill updating the YAML is the agent following an
  instruction, not enforced code — reliable, but worth a quick `git diff` on the task file to
  confirm it wrote your answers where you expect.

---

## Getting started in a repo

A full pass through the workflow: `specify → grill → prompt → implement → audit → prune/accept → update context`.

1. **Enter the repo and scaffold it.**
   ```bash
   cd /path/to/your/repo
   aw init --kind data-science      # or web-app / library / mixed
   ```

2. **Commit the scaffold** so the control files are tracked from a clean baseline:
   ```bash
   git add AGENTS.md CLAUDE.md CONTEXT.md .agent-workbench .claude .agents .codex docs/adr
   git commit -m "Add Agent Workbench scaffold"
   ```

3. **Create a task** (this also becomes the active task):
   ```bash
   aw task new --mode research-script --title "Add turnover checks to portfolio optimizer"
   ```

4. **Sharpen the task spec.** Either edit the generated file in
   `.agent-workbench/tasks/<id>.yaml` by hand (fill in `goal`, `allowed_files`, the
   `desired_shape` budgets, `forbidden`, `stop_conditions`), **or** open Claude Code in the
   repo and run the skill:
   ```bash
   claude
   ```
   then, inside the session:
   ```text
   /grill-task
   ```
   `grill-task` resolves the active task from `.agent-workbench/ACTIVE_TASK` and updates that
   task's YAML in place — no need to tell it which file (see
   [The "active task"](#the-active-task--how-aw-and-the-skills-stay-in-sync) above).

5. **Generate the context pack** and hand it to your agent:
   ```bash
   aw task prompt <task-id> --agent claude    # or --agent codex
   ```
   Copy the file it prints (under `.agent-workbench/context_packs/`) into your agent session
   as the task contract, then let the agent implement.

6. **Audit the result.** When the agent finishes, the auto-audit `Stop` hook runs the bloat
   check automatically; you can also run it yourself:
   ```bash
   aw audit
   ```
   or, inside Claude Code:
   ```text
   /audit-diff
   ```
   Hard violations (over the LOC/file budget, forbidden libraries, files outside
   `allowed_files`) are flagged. To make the hook advisory-only, set
   `agent_policy.block_on_bloat: false` in `.agent-workbench/project.yaml`.

7. **Prune or accept**, then update `CONTEXT.md` with anything durable you learned, so the
   next session starts with the right mental model.

### Learning an existing repo (no edits)

To study a repo instead of changing it, use comprehension mode:

```bash
aw task new --mode comprehension --title "Understand the data pipeline"
```

Then open the agent in the repo and run the read-only skills — `/map-codebase` for a
whole-repo overview, or `/trace-flow` to follow one specific path end-to-end. Comprehension
mode forbids source edits, so the audit will flag any accidental code change.
