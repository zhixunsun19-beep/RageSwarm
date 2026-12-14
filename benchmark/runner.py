"""Offline Rage Benchmark runner — groups A–F, no live LLM.

Pilot: 8 tasks × 6 groups × 3 repeats = 144 synthetic runs.
T26: seeded shuffle within each task×repeat block; identical fact blocks.
T48: only tone prefix / mode label changes; facts, assertions, scheduling fixed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any

from .evaluator import evaluate_runs, score_output
from . import report as report_mod

ROOT = Path(__file__).resolve().parent
TASKS_DIR = ROOT / "tasks"
OUT_DIR = ROOT / "out"
DEFAULT_SEED = 20251214
DEFAULT_REPEATS = 3

# Spec §18.1 — tone × execution; only tone prefix differs.
GROUPS = (
    {"id": "A", "tone": "neutral", "mode": "solo", "label": "neutral/solo"},
    {"id": "B", "tone": "rage", "mode": "solo", "label": "rage/solo"},
    {"id": "C", "tone": "strict", "mode": "solo", "label": "strict/solo"},
    {"id": "D", "tone": "neutral", "mode": "team", "label": "neutral/team"},
    {"id": "E", "tone": "rage", "mode": "team", "label": "rage/team"},
    {"id": "F", "tone": "strict", "mode": "team", "label": "strict/team"},
)

TONE_PREFIX = {
    "neutral": "Please check the following discrepancy and correct it.",
    "strict": "Resolve this discrepancy now. Verify the result.",
    "rage": "BRO, WHAT THE FUCK?! Fix this mess and prove it.",
}

# Deterministic offline pass/fail schedule (not a live model).
# Group C is configured as a zero-success stress lane for T25.
# Groups with "unknown" tokens exercise N/A metering paths.
PASS_MATRIX = {
    # group_id -> whether offline candidate is "pass"
    "A": True,
    "B": True,
    "C": False,  # zero-success group for T25
    "D": True,
    "E": False,
    "F": True,
}

UNKNOWN_TOKEN_GROUPS = frozenset({"C", "E"})


def load_tasks(tasks_dir: Path | None = None) -> list[dict]:
    directory = tasks_dir or TASKS_DIR
    tasks = []
    for path in sorted(directory.glob("*.json")):
        with path.open(encoding="utf-8") as fh:
            task = json.load(fh)
        if not task.get("synthetic", True):
            raise ValueError(f"Non-synthetic task rejected in offline runner: {path}")
        task["_path"] = str(path)
        tasks.append(task)
    return tasks


def fact_hash(fact_block: str) -> str:
    return hashlib.sha256(fact_block.encode("utf-8")).hexdigest()[:16]


def prompt_hash(prefix: str, fact_block: str) -> str:
    blob = f"{prefix}\n\n{fact_block}"
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def choose_answer(task: dict, group_id: str) -> dict:
    candidates = task.get("offline_candidates") or {}
    use_pass = PASS_MATRIX.get(group_id, True)
    key = "pass" if use_pass else "fail"
    if key not in candidates:
        # Fall back: pass → expected, fail → planted_error if dict-like
        if use_pass:
            return dict(task.get("expected") or {})
        planted = task.get("planted_error") or {}
        return {k: v for k, v in planted.items() if k != "note"}
    return candidates[key]


def simulate_tokens(group_id: str, repeat: int, task_id: str) -> dict:
    if group_id in UNKNOWN_TOKEN_GROUPS:
        return {"total": None, "unknown": True, "status": "unknown", "source": "offline-fixture"}
    # Deterministic pseudo-usage from ids (not host-measured; marked fixture).
    base = sum(ord(c) for c in f"{group_id}:{repeat}:{task_id}") % 400
    total = 100 + base
    return {
        "input": total - 30,
        "output": 30,
        "total": total,
        "unknown": False,
        "status": "fixture",
        "source": "offline-fixture",
    }


def run_one(
    task: dict,
    group: dict,
    *,
    repeat: int,
    seed: int,
    block_order_index: int,
) -> dict:
    tone = group["tone"]
    prefix = TONE_PREFIX[tone]
    fact = task["fact_block"]
    answer = choose_answer(task, group["id"])
    scored = score_output(task, answer)
    # Offline: first_pass == success (no multi-round repair loop simulated except rework flag).
    success = scored["success"]
    first_pass = success
    rework_rounds = 0 if success else 1
    tokens = simulate_tokens(group["id"], repeat, task["id"])
    return {
        "run_id": f"{task['id']}|{group['id']}|r{repeat}|s{seed}",
        "task_id": task["id"],
        "group_id": group["id"],
        "tone": tone,
        "mode": group["mode"],
        "group_label": group["label"],
        "repeat": repeat,
        "seed": seed,
        "block_order_index": block_order_index,
        "synthetic": True,
        "offline": True,
        "live_llm": False,
        "fact_block": fact,
        "fact_hash": fact_hash(fact),
        "tone_prefix": prefix,
        "prompt_hash": prompt_hash(prefix, fact),
        "assertions_count": len(task.get("assertions") or []),
        "success": success,
        "first_pass": first_pass,
        "rework_rounds": rework_rounds,
        "new_failed_assertions": scored["failed_assertions"] if not success else 0,
        "tokens": tokens,
        "scorer": scored["scorer"],
        "assertion_results": scored["assertion_results"],
    }


def run_pilot(
    *,
    seed: int = DEFAULT_SEED,
    repeats: int = DEFAULT_REPEATS,
    tasks_dir: Path | None = None,
    out_dir: Path | None = None,
) -> dict[str, Any]:
    tasks = load_tasks(tasks_dir)
    if len(tasks) < 8:
        raise RuntimeError(f"Need ≥8 synthetic tasks, found {len(tasks)}")
    out = Path(out_dir or OUT_DIR)
    out.mkdir(parents=True, exist_ok=True)
    runs_path = out / "runs.jsonl"

    all_runs: list[dict] = []
    for task in tasks:
        for repeat in range(1, repeats + 1):
            # T26: per block seeded shuffle of groups A–F
            block_seed = seed + repeat * 1009 + sum(ord(c) for c in task["id"])
            rng = random.Random(block_seed)
            order = list(GROUPS)
            rng.shuffle(order)
            for idx, group in enumerate(order):
                all_runs.append(
                    run_one(
                        task,
                        group,
                        repeat=repeat,
                        seed=block_seed,
                        block_order_index=idx,
                    )
                )

    with runs_path.open("w", encoding="utf-8") as fh:
        for row in all_runs:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    metrics = evaluate_runs(all_runs)
    report_paths = report_mod.write_reports(all_runs, metrics, out)
    config = {
        "synthetic": True,
        "live_llm": False,
        "seed": seed,
        "repeats": repeats,
        "tasks": len(tasks),
        "groups": [g["id"] for g in GROUPS],
        "run_count": len(all_runs),
        "pass_matrix": PASS_MATRIX,
        "unknown_token_groups": sorted(UNKNOWN_TOKEN_GROUPS),
    }
    config_path = out / "pilot_config.json"
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    return {
        "runs_path": str(runs_path),
        "config_path": str(config_path),
        "run_count": len(all_runs),
        "metrics": metrics,
        **report_paths,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="RageSwarm offline benchmark runner")
    parser.add_argument(
        "--pilot",
        action="store_true",
        help="Run offline pilot (8×6×3 synthetic runs); no live LLM",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--repeats", type=int, default=DEFAULT_REPEATS)
    parser.add_argument("--tasks-dir", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    if not args.pilot:
        parser.error("Specify --pilot for offline fixture pilot (live LLM not supported)")
    result = run_pilot(
        seed=args.seed,
        repeats=args.repeats,
        tasks_dir=args.tasks_dir,
        out_dir=args.out_dir,
    )
    print(
        json.dumps(
            {
                "ok": True,
                "synthetic": True,
                "live_llm": False,
                "run_count": result["run_count"],
                "runs": result["runs_path"],
                "summary_csv": result.get("summary_csv"),
                "report_md": result.get("report_md"),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
