---
name: trace-flow
description: Trace one feature or entry point end-to-end through a repo to build a deep mental model of how it actually works. Use when you (or another agent) need to understand a specific code path before changing or reusing it, without editing source.
---

Do not edit source files. This is comprehension work.

`map-codebase` answers "what is this repo and where do I start?" at the whole-repo level.
`trace-flow` goes deep on ONE thing the human names: a feature, a command, an endpoint,
or a single entry point.

Ask the human what to trace if it is not already specified.

Then follow the real code, not the docs:
- Start at the entry point (CLI arg, route, event handler, `main`, public function).
- Walk each call in order. Quote the actual function/file:line at each hop.
- Note where data is created, transformed, validated, persisted, and returned.
- Note branch points and what decides them.
- Note the external edges: I/O, network, DB, filesystem, other services.
- Flag the parts that are surprising, fragile, or easy to break.

Write the trace to `.agent-workbench/maps/` (or an external reports directory). Include:
- a one-line summary of what this path does
- an ordered call walk (entry -> ... -> result), each step with `file:line`
- the data shape as it moves through the path
- the key decision points and their conditions
- risks / sharp edges in this specific path
- 3-5 questions that test whether the reader understood it

Keep it tight. The goal is a mental model the human can hold, not an exhaustive dump.
