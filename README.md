# LightPLM

LightPLM is a lightweight PLM kit for developers who use Codex. It keeps a small, project-local trace from requirement to design, implementation, test, and verification evidence.

The goal is not to make developers operate a heavy PLM system. The goal is to let Codex keep the traceability records while developers continue to work through natural-language requests.

## What You Get

- Requirement, design, implementation, test, and verification records under `plm/`.
- A machine-readable trace graph: `plm/plm.graph.json`.
- CLI tools for status, validation, new requirement creation, diff checks, reports, and self-tests.
- Codex instructions in `AGENTS.md` and `.agents/skills/lightweight-plm/SKILL.md`.
- Optional Codex Stop hook in `.codex/hooks/plm_stop_gate.py`.
- Codex plugin package under `plugins/lightplm/`.

## Quick Start

Check the current LightPLM state:

```powershell
python tools/plm_status.py
python tools/plm_validate.py
python tools/plm_report.py
```

Create a new requirement trace set:

```powershell
python tools/plm_new.py "部品表を登録できる"
```

Ask Codex:

```text
LightPLM手順に従って、部品表を登録できるようにしてください。
要求IDが必要な場合は既存要求を特定するか、新しい要求を作成してください。
完了前に python tools/plm_status.py と python tools/plm_validate.py を実行してください。
```

## Install Into Another Project

Use the installer from this repository:

```powershell
python install_lightplm.py C:\path\to\your-project
```

Preview first:

```powershell
python install_lightplm.py C:\path\to\your-project --dry-run
```

Then verify inside the target project:

```powershell
python tools/plm_status.py
python tools/plm_acceptance_test.py --quick
```

More details: [INSTALL.md](INSTALL.md)

## Commands

| Command | Purpose |
|---|---|
| `python tools/plm_status.py` | Show current requirements, diagnostics, and next actions. |
| `python tools/plm_new.py "<title>"` | Create a new `REQ/DSN/IMP/TST/VER` trace set. |
| `python tools/plm_from_diff.py` | Check whether changed files are represented in PLM records. |
| `python tools/plm_validate.py` | Validate graph, files, and required trace links. |
| `python tools/plm_report.py` | Generate Markdown and HTML traceability reports. |
| `python tools/plm_acceptance_test.py` | Run LightPLM tool self-tests. |

## Distribution

Build the starter ZIP:

```powershell
python scripts/build_starter_zip.py
```

Distribution guidance: [DISTRIBUTION.md](DISTRIBUTION.md)

## License

LightPLM is distributed under the LightPLM No-Derivatives License v1.0. You may use, copy, and redistribute unmodified LightPLM. Modified redistribution is not allowed.

Project-specific PLM records created by users are not restricted by the LightPLM license.
