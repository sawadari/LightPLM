#!/usr/bin/env python3
"""Codex Stop hook for lightweight PLM validation.

Codex feeds hook input JSON on stdin. This hook runs tools/plm_validate.py.
When validation fails, it returns a Stop-hook block decision. Codex treats that
as a continuation prompt, not as a destructive rollback.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        payload = {}

    cwd = Path(payload.get("cwd") or ".").resolve()
    root = find_repo_root(cwd)
    validator = root / "tools" / "plm_validate.py"

    if not validator.exists():
        print(json.dumps({"continue": True}))
        return 0

    result = subprocess.run(
        [sys.executable, str(validator)],
        cwd=str(root),
        text=True,
        capture_output=True,
        check=False,
    )

    if result.returncode == 0:
        print(json.dumps({"continue": True}))
        return 0

    reason = (
        "軽量PLM検証に失敗しました。以下の suggestion を優先して解消してください。\n"
        "状況確認には `python tools/plm_status.py` を実行できます。\n\n"
        + result.stdout
        + result.stderr
    )
    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    return 0


def find_repo_root(start: Path) -> Path:
    current = start
    for candidate in [current, *current.parents]:
        if (candidate / ".git").exists() or (candidate / "plm").exists():
            return candidate
    return start


if __name__ == "__main__":
    raise SystemExit(main())
