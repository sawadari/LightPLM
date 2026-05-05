#!/usr/bin/env python3
"""Create a new LightPLM requirement trace set."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = ROOT / "plm" / "plm.graph.json"

TYPE_PREFIX = {
    "requirement": "REQ",
    "design": "DSN",
    "implementation": "IMP",
    "test": "TST",
    "verification": "VER",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a new LightPLM requirement and trace documents.")
    parser.add_argument("title", help="Requirement title, for example: 部品表を登録できる")
    parser.add_argument("--status", default="approved", choices=["draft", "approved"], help="Requirement status.")
    parser.add_argument("--id", dest="req_id", help="Optional requirement id, for example REQ-0003.")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be created without writing files.")
    args = parser.parse_args()

    graph = load_graph()
    ids = existing_ids(graph)
    req_id = args.req_id or f"REQ-{next_trace_number(ids):04d}"
    validate_requested_id(req_id, "REQ", ids)
    number = req_id.split("-")[1]
    ids_by_type = {
        "requirement": req_id,
        "design": f"DSN-{number}",
        "implementation": f"IMP-{number}",
        "test": f"TST-{number}",
        "verification": f"VER-{number}",
    }
    for item_type, item_id in ids_by_type.items():
        validate_requested_id(item_id, TYPE_PREFIX[item_type], ids, allow_same=item_type == "requirement" and item_id == req_id)

    planned = planned_files(ids_by_type)
    if args.dry_run:
        print_plan(args.title, ids_by_type, planned)
        return 0

    for path in planned.values():
        if path.exists():
            raise SystemExit(f"Refusing to overwrite existing file: {path.relative_to(ROOT)}")

    write_documents(args.title, args.status, ids_by_type, planned)
    add_graph_items(graph, args.title, args.status, ids_by_type)
    GRAPH_PATH.write_text(json.dumps(graph, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Created {req_id}: {args.title}")
    for item_type, item_id in ids_by_type.items():
        print(f"- {item_type}: {item_id}")
    print("Next: update implementation files, run python tools/plm_validate.py, then record verification evidence.")
    return 0


def load_graph() -> dict[str, Any]:
    if not GRAPH_PATH.exists():
        return {"version": "0.1", "project": ROOT.name, "items": [], "links": []}
    return json.loads(GRAPH_PATH.read_text(encoding="utf-8"))


def existing_ids(graph: dict[str, Any]) -> set[str]:
    return {item["id"] for item in graph.get("items", []) if isinstance(item, dict) and item.get("id")}


def next_trace_number(ids: set[str]) -> int:
    number = 1
    while any(f"{prefix}-{number:04d}" in ids for prefix in TYPE_PREFIX.values()):
        number += 1
    return number


def validate_requested_id(item_id: str, prefix: str, ids: set[str], allow_same: bool = False) -> None:
    if not re.match(rf"^{prefix}-\d{{4}}$", item_id):
        raise SystemExit(f"{item_id} must match {prefix}-xxxx.")
    if item_id in ids and not allow_same:
        raise SystemExit(f"{item_id} already exists.")


def planned_files(ids_by_type: dict[str, str]) -> dict[str, Path]:
    return {
        "requirement": ROOT / "plm" / "requirements" / f"{ids_by_type['requirement']}.md",
        "design": ROOT / "plm" / "design" / f"{ids_by_type['design']}.md",
        "implementation": ROOT / "plm" / "implementation" / f"{ids_by_type['implementation']}.md",
        "test": ROOT / "plm" / "tests" / f"{ids_by_type['test']}.md",
        "verification": ROOT / "plm" / "verification" / f"{ids_by_type['verification']}.md",
    }


def print_plan(title: str, ids_by_type: dict[str, str], planned: dict[str, Path]) -> None:
    print(f"Would create trace set for: {title}")
    for item_type, item_id in ids_by_type.items():
        print(f"- {item_type}: {item_id} -> {planned[item_type].relative_to(ROOT)}")


def write_documents(title: str, status: str, ids_by_type: dict[str, str], planned: dict[str, Path]) -> None:
    req = ids_by_type["requirement"]
    dsn = ids_by_type["design"]
    imp = ids_by_type["implementation"]
    tst = ids_by_type["test"]
    ver = ids_by_type["verification"]
    for path in planned.values():
        path.parent.mkdir(parents=True, exist_ok=True)

    planned["requirement"].write_text(
        f"---\nid: {req}\ntype: requirement\nstatus: {status}\n---\n\n# {req} {title}\n\n## 要求\n\n{title}\n\n## 受け入れ基準\n\n- ユーザーが期待動作を確認できる。\n- 対応するテストまたは検証方法が定義されている。\n\n## Trace\n\n- Design: {dsn}\n- Implementation: {imp}\n- Test: {tst}\n- Verification: {ver}\n",
        encoding="utf-8",
    )
    planned["design"].write_text(
        f"---\nid: {dsn}\ntype: design\nstatus: planned\n---\n\n# {dsn} {title} の設計\n\n## 対象要求\n\n- {req}\n\n## 設計方針\n\n実装前に具体化する。\n",
        encoding="utf-8",
    )
    planned["implementation"].write_text(
        f"---\nid: {imp}\ntype: implementation\nstatus: planned\n---\n\n# {imp} {title} の実装\n\n## 対象要求\n\n- {req}\n\n## 実装ファイル\n\n未定。実装後に `plm/plm.graph.json` の files に追加する。\n",
        encoding="utf-8",
    )
    planned["test"].write_text(
        f"---\nid: {tst}\ntype: test\nstatus: planned\n---\n\n# {tst} {title} のテスト\n\n## 対象要求\n\n- {req}\n\n## テストコマンド\n\n未定。実装後に更新する。\n",
        encoding="utf-8",
    )
    planned["verification"].write_text(
        f"---\nid: {ver}\ntype: verification\nstatus: pending\n---\n\n# {ver} {title} の検証証跡\n\n## 対象要求\n\n- {req}\n\n## 対象テスト\n\n- {tst}\n\n## 実行結果\n\n未実行。\n",
        encoding="utf-8",
    )


def add_graph_items(graph: dict[str, Any], title: str, status: str, ids_by_type: dict[str, str]) -> None:
    req = ids_by_type["requirement"]
    dsn = ids_by_type["design"]
    imp = ids_by_type["implementation"]
    tst = ids_by_type["test"]
    ver = ids_by_type["verification"]
    graph.setdefault("items", []).extend(
        [
            {
                "id": req,
                "type": "requirement",
                "title": title,
                "status": status,
                "doc": f"plm/requirements/{req}.md",
                "acceptance": [
                    "ユーザーが期待動作を確認できる。",
                    "対応するテストまたは検証方法が定義されている。",
                ],
            },
            {"id": dsn, "type": "design", "title": f"{title} の設計", "status": "planned", "doc": f"plm/design/{dsn}.md"},
            {"id": imp, "type": "implementation", "title": f"{title} の実装", "status": "planned", "doc": f"plm/implementation/{imp}.md", "files": []},
            {"id": tst, "type": "test", "title": f"{title} のテスト", "status": "planned", "doc": f"plm/tests/{tst}.md", "command": "", "files": []},
            {"id": ver, "type": "verification", "title": f"{title} の検証証跡", "status": "pending", "doc": f"plm/verification/{ver}.md"},
        ]
    )
    graph.setdefault("links", []).extend(
        [
            {"from": dsn, "to": req, "type": "satisfies"},
            {"from": imp, "to": req, "type": "implements"},
            {"from": tst, "to": req, "type": "verifies"},
            {"from": ver, "to": tst, "type": "evidence_for"},
            {"from": ver, "to": req, "type": "evidences"},
        ]
    )


if __name__ == "__main__":
    raise SystemExit(main())
