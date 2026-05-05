# LightPLM Distribution Guide

This repository is prepared as the distribution source for LightPLM.

## Repository name

Use `LightPLM`.

## What should be published to GitHub

Publish only distribution assets:

- `README.md`
- `INSTALL.md`
- `LICENSE`
- `AGENTS.md`
- `.gitignore`
- `.codex/config.toml`
- `.codex/hooks/plm_stop_gate.py`
- `.agents/skills/lightweight-plm/SKILL.md`
- `docs/`
- `tools/`
- `scripts/`
- `plugins/lightplm/`
- `plm/` source records, excluding generated `plm/reports/`

Do not publish local runtime state:

- `.pkc/`
- `plm/reports/`
- `dist/`
- `tools/__pycache__/`
- local editor/cache files

## Release checklist

1. Run `python tools/plm_status.py`.
2. Run `python tools/plm_validate.py`.
3. Run `python tools/plm_report.py`.
4. Run `python tools/plm_acceptance_test.py --quick`.
5. Run `python scripts/build_starter_zip.py`.
6. Confirm `dist/LightPLM-starter.zip` exists.
7. Publish source repository and attach the ZIP to the release.

## License note

LightPLM uses a no-derivatives source-available license. Redistribution of
unmodified LightPLM is allowed. Distribution of modified LightPLM is not allowed.
Project-specific PLM records created by users are not restricted by the
LightPLM license.

