---
name: lightweight-plm
description: Use when implementing or changing functionality in a project that uses LightPLM traceability from requirement to design, implementation, test, and verification evidence.
---

# LightPLM Workflow

Use this workflow for feature work, bug fixes, tests, and specification changes.

## Before implementation

1. Run `python tools/plm_status.py` when available.
2. Identify the target requirement ID. If the user did not specify one, choose an existing matching requirement or create a new one with `python tools/plm_new.py "<requirement title>"`.
3. Read `plm/plm.graph.json` and the related Markdown files.
4. Confirm that the requirement has links to design, implementation, test, and verification evidence.

## During implementation

1. Keep the code change as small as practical.
2. Update implementation/test/verification files and `plm/plm.graph.json` as the work changes.
3. Record important design choices in `plm/decisions/`.
4. Run `python tools/plm_from_diff.py` before finalizing implementation work.

## Before final response

1. Run `python tools/plm_validate.py`.
2. Run `python tools/plm_report.py`.
3. If tool behavior changed, run `python tools/plm_acceptance_test.py --quick`.
4. Report the final trace table: requirement, design, implementation files, tests, verification evidence, and remaining gaps.

Do not treat a code change as complete when the trace graph is incomplete.
