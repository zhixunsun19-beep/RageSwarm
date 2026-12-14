"""Write summary.csv and report.md from offline benchmark runs."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .evaluator import NA, format_metric


GROUP_ORDER = ("A", "B", "C", "D", "E", "F")


def write_reports(runs: list[dict], metrics: dict, out_dir: Path) -> dict[str, str]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    summary_csv = out_dir / "summary.csv"
    report_md = out_dir / "report.md"

    groups = metrics.get("groups") or {}
    fieldnames = [
        "group_id",
        "started",
        "successes",
        "success_rate",
        "first_pass",
        "first_pass_rate",
        "rework_rounds_total",
        "new_failed_assertions_total",
        "token_coverage",
        "total_tokens",
        "tokens_per_success",
        "unknown_tokens_present",
    ]
    with summary_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for gid in GROUP_ORDER:
            if gid not in groups:
                continue
            g = groups[gid]
            writer.writerow(
                {
                    "group_id": gid,
                    "started": g["started"],
                    "successes": g["successes"],
                    "success_rate": format_metric(g["success_rate"]),
                    "first_pass": g["first_pass"],
                    "first_pass_rate": format_metric(g["first_pass_rate"]),
                    "rework_rounds_total": g["rework_rounds_total"],
                    "new_failed_assertions_total": g["new_failed_assertions_total"],
                    "token_coverage": format_metric(g["token_coverage"]),
                    "total_tokens": format_metric(g["total_tokens"]),
                    "tokens_per_success": format_metric(g["tokens_per_success"]),
                    "unknown_tokens_present": g["unknown_tokens_present"],
                }
            )

    overall = metrics.get("overall") or {}
    lines = [
        "# Rage Benchmark Offline Report",
        "",
        "**Data class:** synthetic offline fixtures. **Live LLM:** not used.",
        "",
        "This report validates scorer and statistics only (spec §18 / v0.5).",
        "Do not treat group differences as evidence about real model tone effects.",
        "",
        "## Overall",
        "",
        f"- Runs: {metrics.get('run_count', len(runs))}",
        f"- Success rate: {format_metric(overall.get('success_rate'))}",
        f"- First-pass rate: {format_metric(overall.get('first_pass_rate'))}",
        f"- Tokens / success: {format_metric(overall.get('tokens_per_success'))}",
        f"- Unknown tokens present: {overall.get('unknown_tokens_present')}",
        "",
        "## Groups A–F",
        "",
        "| Group | Started | Successes | Success rate | First-pass | Tokens/success | Unknown tokens |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for gid in GROUP_ORDER:
        if gid not in groups:
            continue
        g = groups[gid]
        lines.append(
            "| {gid} | {started} | {successes} | {sr} | {fp} | {tps} | {unk} |".format(
                gid=gid,
                started=g["started"],
                successes=g["successes"],
                sr=format_metric(g["success_rate"]),
                fp=format_metric(g["first_pass_rate"]),
                tps=format_metric(g["tokens_per_success"]),
                unk=g["unknown_tokens_present"],
            )
        )

    # Fact-block consistency note (T26 / T48)
    by_task: dict[str, set[str]] = {}
    for run in runs:
        by_task.setdefault(run["task_id"], set()).add(run.get("fact_hash", ""))
    inconsistent = [tid for tid, hashes in by_task.items() if len(hashes) != 1]
    lines.extend(
        [
            "",
            "## Consistency checks",
            "",
            f"- Distinct tasks: {len(by_task)}",
            f"- Tasks with multiple fact_hash values: {len(inconsistent)}",
            "- Tone prefixes differ by group; fact blocks and assertions stay fixed (T48).",
            "- Metrics use N/A for unknown usage and for tokens/success when successes=0 (T25).",
            "",
            "## Limitations",
            "",
            "- Offline candidate answers are fixture schedules, not model outputs.",
            "- Interval estimates are unstable at pilot size; prefer per-task inspection.",
            "- No fee / budget controls are derived from these numbers.",
            "",
        ]
    )
    report_md.write_text("\n".join(lines), encoding="utf-8")
    return {"summary_csv": str(summary_csv), "report_md": str(report_md)}


def load_runs_jsonl(path: Path) -> list[dict]:
    rows = []
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows
