#!/usr/bin/env python3
"""Run acceptance tests for the lightweight PLM tools.

The tests create isolated sample projects under temporary directories, copy the
current PLM tools into them, and verify normal, negative, and load behavior.
"""

from __future__ import annotations

import json
import argparse
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "plm" / "reports" / "tool-acceptance"
REPORT_JSON = REPORT_DIR / "latest.json"
REPORT_MD = REPORT_DIR / "latest.md"


@dataclass(frozen=True)
class SampleProject:
    key: str
    title: str
    normal_count: int
    load_count: int
    load_threshold_seconds: float


@dataclass(frozen=True)
class Profile:
    key: str
    label: str
    prompt: str
    expectation: str


@dataclass
class CommandResult:
    command: str
    returncode: int
    duration_seconds: float
    stdout: str
    stderr: str


SAMPLE_PROJECTS = [
    SampleProject(
        key="sample-alpha",
        title="単一機能に近い小規模サンプル",
        normal_count=2,
        load_count=60,
        load_threshold_seconds=5.0,
    ),
    SampleProject(
        key="sample-beta",
        title="複数要求を持つ中規模サンプル",
        normal_count=8,
        load_count=300,
        load_threshold_seconds=10.0,
    ),
]

PROFILES = [
    Profile(
        key="beginner",
        label="初心者",
        prompt="軽量PLM手順に従って、やりたいことを要求として整理して進めてください。",
        expectation="ユーザーがIDを知らなくても、Codexが要求IDを作成してトレースを成立させる。",
    ),
    Profile(
        key="engineer",
        label="エンジニア",
        prompt="REQ-0001を対象に、設計・実装・テスト・検証証跡を更新してください。",
        expectation="ユーザーが明示した要求IDと実装ファイルをトレースに反映する。",
    ),
    Profile(
        key="expert",
        label="エキスパート",
        prompt="複数要求、Decision、Changeを含めて、トレースと検証証跡を整備してください。",
        expectation="拡張リンクやdraft要求を含んでも、承認済み要求の必須トレースを検証する。",
    ),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run LightPLM tool acceptance tests.")
    parser.add_argument("--sample", choices=[sample.key for sample in SAMPLE_PROJECTS], help="Run one sample project only.")
    parser.add_argument("--profile", choices=[profile.key for profile in PROFILES], help="Run one user profile only.")
    parser.add_argument("--category", choices=["normal", "negative", "load"], help="Run one test category only.")
    parser.add_argument("--quick", action="store_true", help="Run normal and negative tests only.")
    parser.add_argument("--load", action="store_true", help="Run load tests only.")
    args = parser.parse_args()

    results: list[dict[str, Any]] = []
    started = datetime.now().astimezone()

    samples = [sample for sample in SAMPLE_PROJECTS if not args.sample or sample.key == args.sample]
    profiles = [profile for profile in PROFILES if not args.profile or profile.key == args.profile]
    categories = selected_categories(args)

    for sample in samples:
        for profile in profiles:
            if "normal" in categories:
                results.append(run_normal_case(sample, profile))
            if "negative" in categories:
                results.append(run_negative_case(sample, profile))
            if "load" in categories:
                results.append(run_load_case(sample, profile))

    finished = datetime.now().astimezone()
    payload = {
        "generated_at": finished.isoformat(timespec="seconds"),
        "started_at": started.isoformat(timespec="seconds"),
        "finished_at": finished.isoformat(timespec="seconds"),
        "sample_projects": [sample.__dict__ for sample in SAMPLE_PROJECTS],
        "profiles": [profile.__dict__ for profile in PROFILES],
        "results": results,
        "summary": {
            "total": len(results),
            "passed": sum(1 for result in results if result["passed"]),
            "failed": sum(1 for result in results if not result["passed"]),
        },
    }
    write_reports(payload)

    failed = payload["summary"]["failed"]
    print(f"PLM acceptance tests: {payload['summary']['passed']}/{payload['summary']['total']} passed")
    print(f"Wrote {REPORT_JSON.relative_to(ROOT)}")
    print(f"Wrote {REPORT_MD.relative_to(ROOT)}")
    return 1 if failed else 0


def run_normal_case(sample: SampleProject, profile: Profile) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix=f"plm-{sample.key}-{profile.key}-normal-") as tmp:
        project = Path(tmp) / sample.key
        create_sample_project(project, sample, profile, sample.normal_count)

        validate = run_command([sys.executable, "tools/plm_validate.py"], project)
        status = run_command([sys.executable, "tools/plm_status.py"], project)
        new_dry_run = run_command([sys.executable, "tools/plm_new.py", "妥当性テスト追加要求", "--dry-run"], project)
        diff_check = run_command([sys.executable, "tools/plm_from_diff.py"], project)
        report = run_command([sys.executable, "tools/plm_report.py"], project)
        stop_hook = run_stop_hook(project)
        report_exists = (project / "plm" / "reports" / "traceability.md").exists()
        html_report_exists = (project / "plm" / "reports" / "index.html").exists()

        checks = [
            validate.returncode == 0,
            "PLM validation passed" in validate.stdout,
            status.returncode == 0,
            "No validation errors" in status.stdout,
            new_dry_run.returncode == 0,
            "Would create trace set" in new_dry_run.stdout,
            diff_check.returncode == 0,
            report.returncode == 0,
            report_exists,
            html_report_exists,
            stop_hook.returncode == 0,
            '"continue": true' in normalize_json_text(stop_hook.stdout),
        ]
        return case_result(
            sample,
            profile,
            "normal",
            all(checks),
            "valid project should pass validation, generate report, and allow Stop hook",
            [validate, status, new_dry_run, diff_check, report, stop_hook],
            {"requirement_count": sample.normal_count, "report_exists": report_exists, "html_report_exists": html_report_exists},
        )


def run_negative_case(sample: SampleProject, profile: Profile) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix=f"plm-{sample.key}-{profile.key}-negative-") as tmp:
        project = Path(tmp) / sample.key
        create_sample_project(project, sample, profile, sample.normal_count)
        mutation_name, expected = mutate_project_for_negative_case(project, profile)

        validate = run_command([sys.executable, "tools/plm_validate.py"], project)
        status = run_command([sys.executable, "tools/plm_status.py"], project)
        stop_hook = run_stop_hook(project)

        diagnostics = validate.stdout + validate.stderr + status.stdout + status.stderr + stop_hook.stdout + stop_hook.stderr
        checks = [
            validate.returncode != 0,
            status.returncode != 0,
            expected in diagnostics,
            stop_hook.returncode == 0,
            '"decision": "block"' in normalize_json_text(stop_hook.stdout),
        ]
        return case_result(
            sample,
            profile,
            "negative",
            all(checks),
            f"invalid project should be rejected ({mutation_name})",
            [validate, status, stop_hook],
            {"mutation": mutation_name, "expected_diagnostic": expected},
        )


def run_load_case(sample: SampleProject, profile: Profile) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix=f"plm-{sample.key}-{profile.key}-load-") as tmp:
        project = Path(tmp) / sample.key
        create_sample_project(project, sample, profile, sample.load_count)

        validate = run_command([sys.executable, "tools/plm_validate.py"], project)
        status = run_command([sys.executable, "tools/plm_status.py"], project)
        report = run_command([sys.executable, "tools/plm_report.py"], project)
        total_duration = validate.duration_seconds + status.duration_seconds + report.duration_seconds
        report_exists = (project / "plm" / "reports" / "traceability.md").exists()
        html_report_exists = (project / "plm" / "reports" / "index.html").exists()

        checks = [
            validate.returncode == 0,
            status.returncode == 0,
            report.returncode == 0,
            report_exists,
            html_report_exists,
            total_duration <= sample.load_threshold_seconds,
        ]
        return case_result(
            sample,
            profile,
            "load",
            all(checks),
            "large project should validate and report within threshold",
            [validate, status, report],
            {
                "requirement_count": sample.load_count,
                "total_duration_seconds": round(total_duration, 4),
                "threshold_seconds": sample.load_threshold_seconds,
                "report_exists": report_exists,
                "html_report_exists": html_report_exists,
            },
        )


def create_sample_project(project: Path, sample: SampleProject, profile: Profile, count: int) -> None:
    copy_runtime_tools(project)
    ensure_dirs(project)
    write_text(project / "README.md", f"# {sample.title}\n\nProfile: {profile.label}\n")
    write_text(
        project / "docs" / "user-request.md",
        f"# User profile scenario\n\n## Profile\n\n{profile.label}\n\n## Prompt\n\n{profile.prompt}\n\n## Expected behavior\n\n{profile.expectation}\n",
    )

    items: list[dict[str, Any]] = []
    links: list[dict[str, str]] = []

    for index in range(1, count + 1):
        req = f"REQ-{index:04d}"
        dsn = f"DSN-{index:04d}"
        imp = f"IMP-{index:04d}"
        tst = f"TST-{index:04d}"
        ver = f"VER-{index:04d}"
        feature_file = f"src/{profile.key}/feature_{index:04d}.txt"
        test_file = f"tests/{profile.key}/test_{index:04d}.txt"

        write_text(project / feature_file, f"{imp} implementation placeholder for {req}\n")
        write_text(project / test_file, f"{tst} test placeholder for {req}\n")
        write_trace_docs(project, req, dsn, imp, tst, ver, feature_file, test_file, profile)

        items.extend(
            [
                {
                    "id": req,
                    "type": "requirement",
                    "title": f"{profile.label}向けサンプル要求 {index}",
                    "status": "approved",
                    "doc": f"plm/requirements/{req}.md",
                    "acceptance": [
                        f"{profile.label}プロファイルの期待動作を確認できる。",
                        "対応する設計、実装、テスト、検証証跡が接続されている。",
                    ],
                },
                {
                    "id": dsn,
                    "type": "design",
                    "title": f"{req} の設計",
                    "status": "approved",
                    "doc": f"plm/design/{dsn}.md",
                },
                {
                    "id": imp,
                    "type": "implementation",
                    "title": f"{req} の実装",
                    "status": "implemented",
                    "doc": f"plm/implementation/{imp}.md",
                    "files": [feature_file],
                },
                {
                    "id": tst,
                    "type": "test",
                    "title": f"{req} のテスト",
                    "status": "passed",
                    "doc": f"plm/tests/{tst}.md",
                    "command": "python tools/plm_validate.py",
                    "files": [test_file],
                },
                {
                    "id": ver,
                    "type": "verification",
                    "title": f"{req} の検証証跡",
                    "status": "passed",
                    "doc": f"plm/verification/{ver}.md",
                },
            ]
        )
        links.extend(
            [
                {"from": dsn, "to": req, "type": "satisfies"},
                {"from": imp, "to": req, "type": "implements"},
                {"from": tst, "to": req, "type": "verifies"},
                {"from": ver, "to": tst, "type": "evidence_for"},
                {"from": ver, "to": req, "type": "evidences"},
            ]
        )

    if profile.key == "expert":
        add_expert_items(project, items, links)

    graph = {
        "version": "0.1",
        "project": f"{sample.key}-{profile.key}",
        "items": items,
        "links": links,
    }
    write_json(project / "plm" / "plm.graph.json", graph)


def copy_runtime_tools(project: Path) -> None:
    (project / "tools").mkdir(parents=True, exist_ok=True)
    (project / ".codex" / "hooks").mkdir(parents=True, exist_ok=True)
    for tool_name in [
        "plm_validate.py",
        "plm_report.py",
        "plm_status.py",
        "plm_new.py",
        "plm_from_diff.py",
    ]:
        shutil.copy2(ROOT / "tools" / tool_name, project / "tools" / tool_name)
    shutil.copy2(ROOT / ".codex" / "hooks" / "plm_stop_gate.py", project / ".codex" / "hooks" / "plm_stop_gate.py")


def selected_categories(args: argparse.Namespace) -> set[str]:
    if args.load:
        return {"load"}
    if args.quick:
        return {"normal", "negative"}
    if args.category:
        return {args.category}
    return {"normal", "negative", "load"}


def ensure_dirs(project: Path) -> None:
    for relative in [
        "docs",
        "src",
        "tests",
        "plm/requirements",
        "plm/design",
        "plm/implementation",
        "plm/tests",
        "plm/verification",
        "plm/decisions",
        "plm/changes",
        "plm/reports",
    ]:
        (project / relative).mkdir(parents=True, exist_ok=True)


def write_trace_docs(
    project: Path,
    req: str,
    dsn: str,
    imp: str,
    tst: str,
    ver: str,
    feature_file: str,
    test_file: str,
    profile: Profile,
) -> None:
    write_text(
        project / "plm" / "requirements" / f"{req}.md",
        f"---\nid: {req}\ntype: requirement\nstatus: approved\n---\n\n# {req} {profile.label}向け要求\n\n## 受け入れ基準\n\n- 期待動作を確認できる。\n- トレースが接続されている。\n",
    )
    write_text(project / "plm" / "design" / f"{dsn}.md", f"---\nid: {dsn}\ntype: design\nstatus: approved\n---\n\n# {dsn}\n\n対象要求: {req}\n")
    write_text(
        project / "plm" / "implementation" / f"{imp}.md",
        f"---\nid: {imp}\ntype: implementation\nstatus: implemented\n---\n\n# {imp}\n\n対象要求: {req}\n\n実装ファイル: `{feature_file}`\n",
    )
    write_text(
        project / "plm" / "tests" / f"{tst}.md",
        f"---\nid: {tst}\ntype: test\nstatus: passed\n---\n\n# {tst}\n\n対象要求: {req}\n\nテストファイル: `{test_file}`\n",
    )
    write_text(project / "plm" / "verification" / f"{ver}.md", f"---\nid: {ver}\ntype: verification\nstatus: passed\n---\n\n# {ver}\n\n対象要求: {req}\n\n結果: success\n")


def add_expert_items(project: Path, items: list[dict[str, Any]], links: list[dict[str, str]]) -> None:
    write_text(project / "plm" / "decisions" / "DEC-0001.md", "---\nid: DEC-0001\ntype: decision\nstatus: approved\n---\n\n# DEC-0001\n\nExpert profile decision.\n")
    write_text(project / "plm" / "changes" / "CHG-0001.md", "---\nid: CHG-0001\ntype: change\nstatus: open\n---\n\n# CHG-0001\n\nExpert profile change.\n")
    write_text(project / "plm" / "requirements" / "REQ-9001.md", "---\nid: REQ-9001\ntype: requirement\nstatus: draft\n---\n\n# REQ-9001 Draft\n\nDraft requirements do not need complete trace links yet.\n")
    items.extend(
        [
            {
                "id": "DEC-0001",
                "type": "decision",
                "title": "Expert profile decision",
                "status": "approved",
                "doc": "plm/decisions/DEC-0001.md",
            },
            {
                "id": "CHG-0001",
                "type": "change",
                "title": "Expert profile change",
                "status": "open",
                "doc": "plm/changes/CHG-0001.md",
            },
            {
                "id": "REQ-9001",
                "type": "requirement",
                "title": "Draft expert requirement",
                "status": "draft",
                "doc": "plm/requirements/REQ-9001.md",
            },
        ]
    )
    links.extend(
        [
            {"from": "DEC-0001", "to": "REQ-0001", "type": "decides"},
            {"from": "CHG-0001", "to": "REQ-0001", "type": "changes"},
        ]
    )


def mutate_project_for_negative_case(project: Path, profile: Profile) -> tuple[str, str]:
    graph_path = project / "plm" / "plm.graph.json"
    graph = json.loads(graph_path.read_text(encoding="utf-8"))

    if profile.key == "beginner":
        for item in graph["items"]:
            if item["id"] == "REQ-0001":
                item["acceptance"] = []
                break
        write_json(graph_path, graph)
        return "missing acceptance criteria", "Requirement REQ-0001 has no acceptance criteria"

    if profile.key == "engineer":
        target_file = project / "src" / profile.key / "feature_0001.txt"
        target_file.unlink()
        return "missing implementation file", "Item IMP-0001 references missing file"

    graph["links"] = [
        link
        for link in graph["links"]
        if not (link.get("from") == "VER-0001" and link.get("to") == "REQ-0001" and link.get("type") == "evidences")
    ]
    write_json(graph_path, graph)
    return "missing verification evidence link", "Requirement REQ-0001 missing evidences link from verification"


def run_stop_hook(project: Path) -> CommandResult:
    return run_command(
        [sys.executable, ".codex/hooks/plm_stop_gate.py"],
        project,
        input_text=json.dumps({"cwd": str(project)}, ensure_ascii=False),
    )


def run_command(command: list[str], cwd: Path, input_text: str | None = None) -> CommandResult:
    started = time.perf_counter()
    completed = subprocess.run(
        command,
        cwd=str(cwd),
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
    )
    duration = time.perf_counter() - started
    return CommandResult(
        command=" ".join(command),
        returncode=completed.returncode,
        duration_seconds=round(duration, 4),
        stdout=completed.stdout.strip(),
        stderr=completed.stderr.strip(),
    )


def case_result(
    sample: SampleProject,
    profile: Profile,
    category: str,
    passed: bool,
    expectation: str,
    commands: list[CommandResult],
    details: dict[str, Any],
) -> dict[str, Any]:
    return {
        "sample_project": sample.key,
        "sample_project_title": sample.title,
        "profile": profile.key,
        "profile_label": profile.label,
        "category": category,
        "passed": passed,
        "expectation": expectation,
        "details": details,
        "commands": [command.__dict__ for command in commands],
    }


def write_reports(payload: dict[str, Any]) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    write_json(REPORT_JSON, payload)
    write_text(REPORT_MD, render_markdown(payload))


def render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# Lightweight PLM Tool Acceptance Test",
        "",
        f"Generated: {payload['generated_at']}",
        "",
        "## Summary",
        "",
        f"- Total: {summary['total']}",
        f"- Passed: {summary['passed']}",
        f"- Failed: {summary['failed']}",
        "",
        "## Sample Projects",
        "",
        "| Project | Description | Normal Requirements | Load Requirements | Threshold |",
        "|---|---|---:|---:|---:|",
    ]
    for sample in payload["sample_projects"]:
        lines.append(
            f"| {sample['key']} | {sample['title']} | {sample['normal_count']} | {sample['load_count']} | {sample['load_threshold_seconds']}s |"
        )

    lines.extend(
        [
            "",
            "## User Profiles",
            "",
            "| Profile | Prompt Style | Expected Tool Behavior |",
            "|---|---|---|",
        ]
    )
    for profile in payload["profiles"]:
        lines.append(f"| {profile['label']} | {profile['prompt']} | {profile['expectation']} |")

    lines.extend(
        [
            "",
            "## Results",
            "",
            "| Project | Profile | Category | Result | Key Detail | Duration |",
            "|---|---|---|---|---|---:|",
        ]
    )
    for result in payload["results"]:
        status = "PASS" if result["passed"] else "FAIL"
        duration = sum(command["duration_seconds"] for command in result["commands"])
        detail = result["details"].get("mutation") or f"{result['details'].get('requirement_count', '-') } requirements"
        lines.append(
            f"| {result['sample_project']} | {result['profile_label']} | {result['category']} | {status} | {detail} | {duration:.4f}s |"
        )

    failed = [result for result in payload["results"] if not result["passed"]]
    if failed:
        lines.extend(["", "## Failures", ""])
        for result in failed:
            lines.append(f"### {result['sample_project']} / {result['profile_label']} / {result['category']}")
            lines.append("")
            lines.append(result["expectation"])
            lines.append("")
            for command in result["commands"]:
                lines.append(f"- `{command['command']}` returned {command['returncode']}")
                if command["stdout"]:
                    lines.append(f"  - stdout: `{compact(command['stdout'])}`")
                if command["stderr"]:
                    lines.append(f"  - stderr: `{compact(command['stderr'])}`")

    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- Negative tests are expected to fail validation and block the Stop hook.",
            "- Load tests check structural validation/report generation time, not application runtime performance.",
            "- Profile tests check that PLM tool behavior is stable for beginner, engineer, and expert usage patterns.",
            "",
        ]
    )
    return "\n".join(lines)


def normalize_json_text(text: str) -> str:
    try:
        return json.dumps(json.loads(text), ensure_ascii=False)
    except json.JSONDecodeError:
        return text


def compact(text: str, limit: int = 240) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
