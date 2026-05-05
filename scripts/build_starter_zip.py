#!/usr/bin/env python3
"""Build the LightPLM starter ZIP."""

from __future__ import annotations

import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
ZIP_PATH = DIST / "LightPLM-starter.zip"

EXCLUDE_PARTS = {
    ".git",
    ".pkc",
    "__pycache__",
    "dist",
}

EXCLUDE_PREFIXES = {
    "plm/reports/",
}

INCLUDE_ROOT_FILES = {
    ".gitignore",
    "AGENTS.md",
    "DISTRIBUTION.md",
    "INSTALL.md",
    "LICENSE",
    "README.md",
    "install_lightplm.py",
}

INCLUDE_DIRS = {
    ".agents",
    ".codex",
    "docs",
    "plm",
    "plugins",
    "scripts",
    "tools",
}


def main() -> int:
    DIST.mkdir(parents=True, exist_ok=True)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()

    files = [path for path in ROOT.rglob("*") if path.is_file() and should_include(path)]
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            archive.write(path, path.relative_to(ROOT).as_posix())

    print(f"Wrote {ZIP_PATH.relative_to(ROOT)}")
    print(f"Files: {len(files)}")
    return 0


def should_include(path: Path) -> bool:
    rel = path.relative_to(ROOT).as_posix()
    parts = set(path.relative_to(ROOT).parts)
    if parts & EXCLUDE_PARTS:
        return False
    if any(rel.startswith(prefix) for prefix in EXCLUDE_PREFIXES):
        return False
    if path.name.endswith((".pyc", ".pyo")):
        return False
    if rel in INCLUDE_ROOT_FILES:
        return True
    first = path.relative_to(ROOT).parts[0]
    return first in INCLUDE_DIRS


if __name__ == "__main__":
    raise SystemExit(main())
