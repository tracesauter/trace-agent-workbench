---
name: map-codebase
description: Build a human-readable map of a local or public repo without changing code.
---

Do not edit source files.

Use deterministic scan outputs if available.
Explore the repo to answer:
- What is this repo for?
- What are the entry points?
- What files should a human read first?
- What are the core concepts?
- How does data/control flow through the system?
- What conventions are implicit?
- Where are tests/checks?
- Which areas are risky to change?

Write reports to `.agent-workbench/maps/` or an external reports directory.
End with a learning path and questions to test understanding.