#!/usr/bin/env python3
"""Show a concise LightPLM project status."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from plm_validate import ROOT, load_graph, validate_graph


REQUIRED_LINKS = {
    "satisfies": "Design",
    "implements": "Implementation",
    "verifies": "Test",
    "evidences": "Evidence",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Show LightPLM status and next actions.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    args = parser.parse_args()

    graph = load_graph()
    status = build_status(graph)
    if args.json:
        print(json.dumps(status, indent=2, ensure_ascii=False))
    else:
        print_human(status)
    return 1 if status["diagnostics"] else 0


def build_status(graph: dict[str, Any]) -> dict[str, Any]:
    items = graph.get("items", [])
    links = graph.get("links", [])
    by_id = {item.get("id"): item for item in items if isinstance(item, dict) and item.get("id")}
    incoming = defaultdict(list)
    for link in links:
        if isinstance(link, dict):
            incoming[link.get("to")].append(link)

    requirements = [item for item in items if isinstance(item, dict) and item.get("type") == "requirement"]
    requirement_rows = []
    for req in sorted(requirements, key=lambda item: item.get("id", "")):
        req_id = req.get("id")
        incoming_types = {link.get("type") for link in incoming.get(req_id, [])}
        missing = [
            label
            for link_type, label in REQUIRED_LINKS.items()
            if req.get("status") not in {"draft", "retired"} and link_type not in incoming_types
        ]
        requirement_rows.append(
            {
                "id": req_id,
                "title": req.get("title", ""),
                "status": req.get("status", ""),
                "acceptance_count": len(req.get("acceptance") or []),
                "missing": missing,
            }
        )

    diagnostics = validate_graph(graph, ROOT)
    type_counts = Counter(item.get("type", "unknown") for item in items if isinstance(item, dict))
    next_actions = [diagnostic.suggestion for diagnostic in diagnostics[:5]]
    if not next_actions:
        next_actions = [
            "Run python tools/plm_report.py to refresh Markdown and HTML traceability reports.",
            "For new work, run python tools/plm_new.py \"<request title>\" or ask Codex to follow the LightPLM workflow.",
            "Run python tools/plm_from_diff.py before finalizing implementation work.",
        ]

    return {
        "project": graph.get("project", ""),
        "item_count": len(items),
        "link_count": len(links),
        "type_counts": dict(sorted(type_counts.items())),
        "requirements": requirement_rows,
        "diagnostics": [{"message": diag.message, "suggestion": diag.suggestion} for diag in diagnostics],
        "next_actions": next_actions,
        "complete": not diagnostics,
    }


def print_human(status: dict[str, Any]) -> None:
    print("LightPLM Status")
    print(f"- Project: {status['project'] or '-'}")
    print(f"- Items: {status['item_count']}")
    print(f"- Links: {status['link_count']}")
    print("- Item types:")
    for item_type, count in status["type_counts"].items():
        print(f"  - {item_type}: {count}")

    print("\nRequirements")
    for req in status["requirements"]:
        missing = ", ".join(req["missing"]) if req["missing"] else "complete"
        print(f"- {req['id']} [{req['status']}] {req['title']} ({missing})")

    if status["diagnostics"]:
        print("\nDiagnostics")
        for diagnostic in status["diagnostics"]:
            print(f"- {diagnostic['message']}")
            print(f"  suggestion: {diagnostic['suggestion']}")
    else:
        print("\nDiagnostics")
        print("- No validation errors.")

    print("\nNext actions")
    for action in status["next_actions"]:
        print(f"- {action}")


if __name__ == "__main__":
    raise SystemExit(main())
