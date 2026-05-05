#!/usr/bin/env python3
"""Detect changed files that are not represented in the LightPLM trace graph."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = ROOT / "plm" / "plm.graph.json"
IGNORED_PREFIXES = (".pkc/", "plm/", ".codex/", ".agents/", "docs/", "tools/")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check changed files against LightPLM implementation/test file references.")
    parser.add_argument("--staged", action="store_true", help="Check staged diff instead of working tree status.")
    parser.add_argument("--json", action="store_true", help="Print JSON.")
    parser.add_argument("--include-plm", action="store_true", help="Do not ignore PLM/tool/doc files.")
    args = parser.parse_args()

    graph = load_graph()
    changed = changed_files(args.staged)
    referenced = referenced_files(graph)
    actionable = []
    notes = []

    for path in changed:
        normalized = path.replace("\\", "/").lstrip("./")
        if normalized in {".", ""}:
            notes.append("Git reported the project directory as a single untracked entry. Initialize or narrow the Git repository for precise diff checks.")
            continue
        if not args.include_plm and normalized.startswith(IGNORED_PREFIXES):
            continue
        if normalized not in referenced:
            actionable.append(normalized)

    result = {
        "changed_files": changed,
        "unreferenced_changed_files": sorted(set(actionable)),
        "referenced_file_count": len(referenced),
        "notes": notes,
        "complete": not actionable,
    }

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print_human(result)
    return 1 if actionable else 0


def load_graph() -> dict[str, Any]:
    if not GRAPH_PATH.exists():
        raise SystemExit(f"Missing graph file: {GRAPH_PATH.relative_to(ROOT)}")
    return json.loads(GRAPH_PATH.read_text(encoding="utf-8"))


def referenced_files(graph: dict[str, Any]) -> set[str]:
    refs = set()
    for item in graph.get("items", []):
        if not isinstance(item, dict):
            continue
        if item.get("type") not in {"implementation", "test", "verification"}:
            continue
        for file_path in item.get("files", []) or []:
            refs.add(str(file_path).replace("\\", "/").lstrip("./"))
    return refs


def changed_files(staged: bool) -> list[str]:
    args = ["git", "-C", str(ROOT)]
    if staged:
        args.extend(["diff", "--name-only", "--cached", "--", "."])
    else:
        args.extend(["status", "--short", "--", "."])
    completed = subprocess.run(args, text=True, capture_output=True, check=False)
    if completed.returncode != 0:
        return []
    if staged:
        return [line.strip() for line in completed.stdout.splitlines() if line.strip()]
    paths = []
    for line in completed.stdout.splitlines():
        if not line.strip():
            continue
        paths.append(line[3:].strip().strip('"'))
    return paths


def print_human(result: dict[str, Any]) -> None:
    print("LightPLM Diff Check")
    for note in result["notes"]:
        print(f"- note: {note}")
    if result["unreferenced_changed_files"]:
        print("- Changed files not referenced by implementation/test/verification items:")
        for path in result["unreferenced_changed_files"]:
            print(f"  - {path}")
        print("- suggestion: Add the file path to the relevant IMP/TST/VER item in plm/plm.graph.json, or document why it is outside PLM scope.")
    else:
        print("- No unreferenced changed implementation/test files detected.")


if __name__ == "__main__":
    raise SystemExit(main())
