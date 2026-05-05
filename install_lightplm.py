#!/usr/bin/env python3
"""Install LightPLM into an existing project."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


SOURCE_ROOT = Path(__file__).resolve().parent

TOOL_FILES = [
    "plm_status.py",
    "plm_new.py",
    "plm_from_diff.py",
    "plm_validate.py",
    "plm_report.py",
    "plm_acceptance_test.py",
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Install LightPLM into a target project.")
    parser.add_argument("target", nargs="?", default=".", help="Target project directory.")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing files.")
    parser.add_argument("--force", action="store_true", help="Overwrite existing LightPLM files.")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        if args.dry_run:
            print(f"Would create target directory: {target}")
        else:
            target.mkdir(parents=True)

    actions: list[str] = []
    copy_distribution_files(target, args.force, args.dry_run, actions)
    ensure_codex_config(target, args.dry_run, actions)
    ensure_agents(target, args.dry_run, actions)
    ensure_starter_plm(target, args.force, args.dry_run, actions)

    print("LightPLM install plan" if args.dry_run else "LightPLM install complete")
    for action in actions:
        print(f"- {action}")
    print("Next:")
    print("- python tools/plm_status.py")
    print("- python tools/plm_acceptance_test.py --quick")
    return 0


def copy_distribution_files(target: Path, force: bool, dry_run: bool, actions: list[str]) -> None:
    for tool in TOOL_FILES:
        copy_file(SOURCE_ROOT / "tools" / tool, target / "tools" / tool, force, dry_run, actions)
    copy_file(SOURCE_ROOT / "install_lightplm.py", target / "install_lightplm.py", force, dry_run, actions)
    copy_file(SOURCE_ROOT / "docs" / "lightweight-plm-usage.md", target / "docs" / "lightweight-plm-usage.md", force, dry_run, actions)
    copy_file(SOURCE_ROOT / ".agents" / "skills" / "lightweight-plm" / "SKILL.md", target / ".agents" / "skills" / "lightweight-plm" / "SKILL.md", force, dry_run, actions)
    copy_file(SOURCE_ROOT / ".codex" / "hooks" / "plm_stop_gate.py", target / ".codex" / "hooks" / "plm_stop_gate.py", force, dry_run, actions)
    copy_file(SOURCE_ROOT / "LICENSE", target / "LICENSE.LightPLM", force, dry_run, actions)


def ensure_codex_config(target: Path, dry_run: bool, actions: list[str]) -> None:
    path = target / ".codex" / "config.toml"
    block = """[features]
codex_hooks = true

[[hooks.Stop]]
[[hooks.Stop.hooks]]
type = "command"
command = 'python ".codex/hooks/plm_stop_gate.py"'
timeout = 30
statusMessage = "Checking lightweight PLM traceability"
"""
    if path.exists():
        current = path.read_text(encoding="utf-8")
        if "plm_stop_gate.py" in current:
            actions.append("kept existing .codex/config.toml LightPLM hook")
            return
        new_text = current.rstrip() + "\n\n# LightPLM hook\n" + block
        write_text(path, new_text, dry_run)
        actions.append("updated .codex/config.toml with LightPLM Stop hook")
        return
    write_text(path, block, dry_run)
    actions.append("created .codex/config.toml")


def ensure_agents(target: Path, dry_run: bool, actions: list[str]) -> None:
    path = target / "AGENTS.md"
    block = """<!-- LIGHTPLM:AGENTS:START -->
## Lightweight PLM Rules

Codex must follow the LightPLM workflow for feature work, bug fixes, tests, and specification changes.

Before implementation, identify or create the target requirement ID, inspect `plm/plm.graph.json`, and confirm links to design, implementation, test, and verification evidence.

Before final response, run `python tools/plm_status.py` and `python tools/plm_validate.py`, update the related Markdown and graph records, and report the requirement, design, implementation, test, verification evidence, and remaining gaps.
<!-- LIGHTPLM:AGENTS:END -->
"""
    if path.exists():
        current = path.read_text(encoding="utf-8")
        if "LIGHTPLM:AGENTS:START" in current:
            actions.append("kept existing AGENTS.md LightPLM block")
            return
        write_text(path, current.rstrip() + "\n\n" + block, dry_run)
        actions.append("updated AGENTS.md with LightPLM rules")
        return
    write_text(path, "# Repository Instructions\n\n" + block, dry_run)
    actions.append("created AGENTS.md")


def ensure_starter_plm(target: Path, force: bool, dry_run: bool, actions: list[str]) -> None:
    graph_path = target / "plm" / "plm.graph.json"
    if graph_path.exists() and not force:
        actions.append("kept existing plm/plm.graph.json")
        return

    files = {
        "plm/requirements/REQ-0001.md": starter_req(),
        "plm/design/DSN-0001.md": starter_doc("DSN-0001", "design", "planned", "LightPLM initial design", "対象要求: REQ-0001"),
        "plm/implementation/IMP-0001.md": starter_doc("IMP-0001", "implementation", "planned", "LightPLM initial implementation", "Installed LightPLM files are tracked here."),
        "plm/tests/TST-0001.md": starter_doc("TST-0001", "test", "planned", "LightPLM initial validation", "Command: `python tools/plm_validate.py`"),
        "plm/verification/VER-0001.md": starter_doc("VER-0001", "verification", "pending", "LightPLM initial verification", "Run validation and record results here."),
        "plm/decisions/DEC-0001.md": starter_doc("DEC-0001", "decision", "approved", "LightPLM record policy", "Markdown is human-facing. `plm/plm.graph.json` is machine-readable."),
    }
    for relative, content in files.items():
        write_text(target / relative, content, dry_run)

    graph = {
        "version": "0.1",
        "project": target.name,
        "items": [
            {
                "id": "REQ-0001",
                "type": "requirement",
                "title": "LightPLMを利用できる",
                "status": "approved",
                "doc": "plm/requirements/REQ-0001.md",
                "acceptance": [
                    "LightPLMの基本コマンドを実行できる。",
                    "要求・設計・実装・テスト・検証証跡が接続されている。",
                ],
            },
            {"id": "DSN-0001", "type": "design", "title": "LightPLM initial design", "status": "planned", "doc": "plm/design/DSN-0001.md"},
            {"id": "IMP-0001", "type": "implementation", "title": "LightPLM installation", "status": "planned", "doc": "plm/implementation/IMP-0001.md", "files": []},
            {"id": "TST-0001", "type": "test", "title": "LightPLM validation", "status": "planned", "doc": "plm/tests/TST-0001.md", "command": "python tools/plm_validate.py", "files": []},
            {"id": "VER-0001", "type": "verification", "title": "LightPLM verification", "status": "pending", "doc": "plm/verification/VER-0001.md"},
            {"id": "DEC-0001", "type": "decision", "title": "LightPLM record policy", "status": "approved", "doc": "plm/decisions/DEC-0001.md"},
        ],
        "links": [
            {"from": "DSN-0001", "to": "REQ-0001", "type": "satisfies"},
            {"from": "IMP-0001", "to": "REQ-0001", "type": "implements"},
            {"from": "TST-0001", "to": "REQ-0001", "type": "verifies"},
            {"from": "VER-0001", "to": "TST-0001", "type": "evidence_for"},
            {"from": "VER-0001", "to": "REQ-0001", "type": "evidences"},
            {"from": "DEC-0001", "to": "REQ-0001", "type": "decides"},
        ],
    }
    write_text(graph_path, json.dumps(graph, indent=2, ensure_ascii=False) + "\n", dry_run)
    actions.append("created starter plm/ records")


def starter_req() -> str:
    return """---
id: REQ-0001
type: requirement
status: approved
---

# REQ-0001 LightPLMを利用できる

## 要求

このProjectでLightPLMを利用できる。

## 受け入れ基準

- LightPLMの基本コマンドを実行できる。
- 要求・設計・実装・テスト・検証証跡が接続されている。
"""


def starter_doc(item_id: str, item_type: str, status: str, title: str, body: str) -> str:
    return f"""---
id: {item_id}
type: {item_type}
status: {status}
---

# {item_id} {title}

{body}
"""


def copy_file(source: Path, dest: Path, force: bool, dry_run: bool, actions: list[str]) -> None:
    if dest.exists() and not force:
        actions.append(f"kept existing {dest.relative_to(dest.parents[1])}")
        return
    if not dry_run:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
    actions.append(f"copied {dest}")


def write_text(path: Path, text: str, dry_run: bool) -> None:
    if dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
