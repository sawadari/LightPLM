# Install LightPLM

LightPLM can be used in three ways.

## 1. Start a new project

Use the LightPLM repository as the starting point for a new project, then run:

```powershell
python tools/plm_status.py
python tools/plm_acceptance_test.py --quick
```

## 2. Install into an existing project

From the LightPLM repository, run:

```powershell
python install_lightplm.py C:\path\to\your-project
```

Then move to the target project and verify:

```powershell
cd C:\path\to\your-project
python tools/plm_status.py
python tools/plm_acceptance_test.py --quick
```

The installer does not overwrite existing files unless `--force` is specified.
Use `--dry-run` first if you want to preview changes.

```powershell
python install_lightplm.py C:\path\to\your-project --dry-run
```

## 3. Use the starter ZIP

Build the ZIP locally:

```powershell
python scripts/build_starter_zip.py
```

The ZIP is written to `dist/LightPLM-starter.zip`. Extract it into a temporary
folder, then run the installer from the extracted folder.

## Codex usage

After installation, ask Codex:

```text
LightPLM手順に従って、部品表を登録できるようにしてください。
要求IDが必要な場合は既存要求を特定するか、新しい要求を作成してください。
完了前に python tools/plm_status.py と python tools/plm_validate.py を実行してください。
```

