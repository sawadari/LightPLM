#!/usr/bin/env python3
"""Generate a simple Markdown traceability report."""

from __future__ import annotations

import json
from html import escape
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = ROOT / "plm" / "plm.graph.json"
REPORT_PATH = ROOT / "plm" / "reports" / "traceability.md"
HTML_REPORT_PATH = ROOT / "plm" / "reports" / "index.html"


def main() -> int:
    graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    items = {item["id"]: item for item in graph.get("items", [])}
    incoming = defaultdict(list)
    for link in graph.get("links", []):
        incoming[link["to"]].append(link)

    rows = []
    for item_id, item in sorted(items.items()):
        if item.get("type") != "requirement":
            continue
        links = incoming.get(item_id, [])
        rows.append(
            {
                "requirement": item_id,
                "title": item.get("title", ""),
                "status": item.get("status", ""),
                "designs": linked_sources(links, items, "satisfies"),
                "implementations": linked_sources(links, items, "implements"),
                "tests": linked_sources(links, items, "verifies"),
                "evidence": linked_sources(links, items, "evidences"),
            }
        )

    lines = [
        "# Traceability Report",
        "",
        "| Requirement | Status | Designs | Implementations | Tests | Evidence |",
        "|---|---:|---|---|---|---|",
    ]

    for row in rows:
        lines.append(
            "| {req} | {status} | {designs} | {impls} | {tests} | {evidence} |".format(
                req=row["requirement"],
                status=row["status"],
                designs=", ".join(row["designs"]) or "-",
                impls=", ".join(row["implementations"]) or "-",
                tests=", ".join(row["tests"]) or "-",
                evidence=", ".join(row["evidence"]) or "-",
            )
        )

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    HTML_REPORT_PATH.write_text(render_html(rows), encoding="utf-8")
    print(f"Wrote {REPORT_PATH.relative_to(ROOT)}")
    print(f"Wrote {HTML_REPORT_PATH.relative_to(ROOT)}")
    return 0


def linked_sources(links, items, link_type):
    result = []
    for link in links:
        if link.get("type") != link_type:
            continue
        source = link.get("from")
        if source in items:
            result.append(source)
    return result


def render_html(rows):
    total = len(rows)
    complete = sum(1 for row in rows if is_complete(row))
    incomplete = total - complete
    body_rows = "\n".join(render_row(row) for row in rows)
    return f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>LightPLM Traceability</title>
  <style>
    :root {{ color-scheme: light; --ok:#166534; --warn:#92400e; --bad:#b91c1c; --line:#d8dee8; --bg:#f6f7f9; --panel:#fff; --ink:#111827; --muted:#667085; }}
    body {{ margin:0; font-family:"Segoe UI","Yu Gothic UI",Meiryo,sans-serif; background:var(--bg); color:var(--ink); }}
    header {{ background:var(--panel); border-bottom:1px solid var(--line); padding:18px 24px; }}
    main {{ max-width:1180px; margin:0 auto; padding:18px 24px 32px; }}
    h1 {{ margin:0 0 8px; font-size:22px; }}
    .summary {{ display:flex; gap:10px; flex-wrap:wrap; margin-top:12px; }}
    .metric {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:10px 12px; min-width:120px; }}
    .metric strong {{ display:block; font-size:20px; }}
    table {{ width:100%; border-collapse:collapse; background:var(--panel); border:1px solid var(--line); border-radius:8px; overflow:hidden; }}
    th, td {{ border-bottom:1px solid var(--line); padding:10px; text-align:left; vertical-align:top; }}
    th {{ font-size:12px; color:var(--muted); background:#f9fafb; }}
    tr:last-child td {{ border-bottom:0; }}
    .badge {{ display:inline-block; border-radius:999px; padding:2px 8px; font-size:12px; font-weight:650; }}
    .ok {{ color:var(--ok); background:#dcfce7; }}
    .warn {{ color:var(--warn); background:#fef3c7; }}
    .bad {{ color:var(--bad); background:#fee2e2; }}
    .ids {{ font-family:Consolas,monospace; font-size:12px; }}
  </style>
</head>
<body>
  <header>
    <h1>LightPLM Traceability</h1>
    <div>要求ごとの設計・実装・テスト・検証証跡の接続状態です。</div>
    <div class="summary">
      <div class="metric"><strong>{total}</strong>Total</div>
      <div class="metric"><strong>{complete}</strong>Complete</div>
      <div class="metric"><strong>{incomplete}</strong>Needs Attention</div>
    </div>
  </header>
  <main>
    <table>
      <thead>
        <tr><th>Requirement</th><th>Status</th><th>Trace</th><th>State</th></tr>
      </thead>
      <tbody>
        {body_rows}
      </tbody>
    </table>
  </main>
</body>
</html>
"""


def render_row(row):
    state = "Complete" if is_complete(row) else "Needs attention"
    badge = "ok" if is_complete(row) else "bad"
    trace = (
        f"Design: {ids(row['designs'])}<br>"
        f"Implementation: {ids(row['implementations'])}<br>"
        f"Tests: {ids(row['tests'])}<br>"
        f"Evidence: {ids(row['evidence'])}"
    )
    return (
        "<tr>"
        f"<td><div class=\"ids\">{escape(row['requirement'])}</div><div>{escape(row['title'])}</div></td>"
        f"<td>{escape(row['status'])}</td>"
        f"<td>{trace}</td>"
        f"<td><span class=\"badge {badge}\">{state}</span></td>"
        "</tr>"
    )


def ids(values):
    return escape(", ".join(values) if values else "-")


def is_complete(row):
    if row["status"] in {"draft", "retired"}:
        return True
    return bool(row["designs"] and row["implementations"] and row["tests"] and row["evidence"])


if __name__ == "__main__":
    raise SystemExit(main())
