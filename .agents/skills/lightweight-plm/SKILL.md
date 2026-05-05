---
name: lightweight-plm
description: Use this skill when implementing or changing functionality that must preserve traceability from requirement to design, implementation, test, and verification evidence.
---

# Lightweight PLM workflow

Use this workflow for feature work, bug fixes, tests, and specification changes.

1. Identify the target requirement IDs. If none exist, create new `REQ-xxxx` documents and graph items.
2. Read `plm/plm.graph.json` and related Markdown documents before editing code.
3. Confirm or create links from requirement to design, implementation, test, and verification.
4. Implement the smallest change that satisfies the requirement and its acceptance criteria.
5. Add or update tests. Prefer tests linked to requirement IDs in names or comments.
6. Record important design choices in `plm/decisions/`.
7. Update `plm/plm.graph.json`.
8. Run `python3 tools/plm_validate.py`.
9. Report the final trace table: requirement, design, implementation files, tests, verification evidence, remaining gaps.

Do not treat a code change as complete when the trace graph is incomplete.
