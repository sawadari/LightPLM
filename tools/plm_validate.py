#!/usr/bin/env python3
"""Validate the lightweight PLM graph.

This script intentionally avoids external dependencies so it can run in a fresh
Codex environment.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = ROOT / "plm" / "plm.graph.json"

REQUIRED_TRACE_FOR_APPROVED_REQ = {
    "satisfies": "design",
    "implements": "implementation",
    "verifies": "test",
    "evidences": "verification",
}

VALID_PREFIX_BY_TYPE = {
    "requirement": "REQ",
    "design": "DSN",
    "implementation": "IMP",
    "test": "TST",
    "verification": "VER",
    "decision": "DEC",
    "change": "CHG",
}


@dataclass(frozen=True)
class Diagnostic:
    message: str
    suggestion: str


def load_graph() -> dict[str, Any]:
    if not GRAPH_PATH.exists():
        fail(f"Missing graph file: {GRAPH_PATH.relative_to(ROOT)}")
    try:
        return json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in {GRAPH_PATH.relative_to(ROOT)}: {exc}")


def validate_graph(graph: dict[str, Any], root: Path = ROOT) -> list[Diagnostic]:
    errors: list[Diagnostic] = []
    items = graph.get("items", [])
    links = graph.get("links", [])

    if not isinstance(items, list):
        return [Diagnostic("graph.items must be a list", "Set graph.items to an array in plm/plm.graph.json.")]
    if not isinstance(links, list):
        return [Diagnostic("graph.links must be a list", "Set graph.links to an array in plm/plm.graph.json.")]

    by_id: dict[str, dict[str, Any]] = {}
    for item in items:
        if not isinstance(item, dict):
            errors.append(Diagnostic("Every item must be an object", "Replace the invalid item with a JSON object containing id, type, title, and status."))
            continue
        item_id = item.get("id")
        item_type = item.get("type")
        if not item_id or not item_type:
            errors.append(Diagnostic(f"Item missing id or type: {item}", "Add both id and type to the item, for example REQ-0001 with type requirement."))
            continue
        if item_id in by_id:
            errors.append(Diagnostic(f"Duplicate item id: {item_id}", f"Keep only one item with id {item_id}, or assign a new unique id."))
        by_id[item_id] = item
        expected_prefix = VALID_PREFIX_BY_TYPE.get(item_type)
        if expected_prefix and not item_id.startswith(expected_prefix + "-"):
            errors.append(Diagnostic(
                f"Item {item_id} type {item_type} should use prefix {expected_prefix}-",
                f"Rename the item to the next available {expected_prefix}-xxxx id and update all links that reference it.",
            ))
        doc = item.get("doc")
        if doc and not (root / doc).exists():
            errors.append(Diagnostic(
                f"Item {item_id} references missing doc: {doc}",
                f"Create {doc}, or update the doc field for {item_id} to an existing Markdown file.",
            ))
        for file_path in item.get("files", []) or []:
            if not (root / file_path).exists():
                errors.append(Diagnostic(
                    f"Item {item_id} references missing file: {file_path}",
                    f"Create {file_path}, remove it from {item_id}.files, or replace it with the actual implementation/test file path.",
                ))

    incoming_by_target: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for link in links:
        if not isinstance(link, dict):
            errors.append(Diagnostic("Every link must be an object", "Replace the invalid link with a JSON object containing from, to, and type."))
            continue
        source = link.get("from")
        target = link.get("to")
        link_type = link.get("type")
        if not source or not target or not link_type:
            errors.append(Diagnostic(f"Link missing from/to/type: {link}", "Add from, to, and type to the link."))
            continue
        if source not in by_id:
            errors.append(Diagnostic(f"Link source does not exist: {source}", f"Create item {source}, or change the link source to an existing item id."))
        if target not in by_id:
            errors.append(Diagnostic(f"Link target does not exist: {target}", f"Create item {target}, or change the link target to an existing item id."))
        incoming_by_target[target].append(link)

    for item_id, item in by_id.items():
        if item.get("type") != "requirement":
            continue
        status = item.get("status")
        if status in {"draft", "retired"}:
            continue
        acceptance = item.get("acceptance") or []
        if not acceptance:
            errors.append(Diagnostic(
                f"Requirement {item_id} has no acceptance criteria",
                f"Add at least one acceptance criterion to {item_id}.acceptance in plm/plm.graph.json and the requirement Markdown.",
            ))
        incoming = incoming_by_target.get(item_id, [])
        incoming_types = {link.get("type") for link in incoming}
        for required_link_type, source_type in REQUIRED_TRACE_FOR_APPROVED_REQ.items():
            if required_link_type not in incoming_types:
                prefix = VALID_PREFIX_BY_TYPE.get(source_type, source_type.upper())
                errors.append(Diagnostic(
                    f"Requirement {item_id} missing {required_link_type} link from {source_type}",
                    f"Create or identify a {source_type} item, then add a link like "
                    f'{{"from":"{prefix}-xxxx","to":"{item_id}","type":"{required_link_type}"}}.',
                ))

    return errors


def format_errors(errors: list[Diagnostic]) -> str:
    lines: list[str] = []
    for error in errors:
        lines.append(f"- {error.message}")
        lines.append(f"  suggestion: {error.suggestion}")
    return "\n".join(lines)


def fail(message: str) -> None:
    print(f"PLM validation failed: {message}")
    sys.exit(1)


def main() -> int:
    graph = load_graph()
    errors = validate_graph(graph)
    if errors:
        print("PLM validation failed:")
        print(format_errors(errors))
        return 1
    print("PLM validation passed: graph, documents, and required trace links are consistent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
