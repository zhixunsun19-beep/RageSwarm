"""Offline Rage Benchmark scoring and group metrics (stdlib only).

T25: never divide by zero; never coerce unknown token usage to 0.
Unknown / incomplete metering stays N/A.
"""

from __future__ import annotations

from typing import Any


NA = "N/A"


def _dig(obj: Any, path: str) -> Any:
    cur = obj
    for part in path.split("."):
        if isinstance(cur, dict):
            if part not in cur:
                return object()
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit():
            idx = int(part)
            if idx < 0 or idx >= len(cur):
                return object()
            cur = cur[idx]
        else:
            return object()
    return cur


def check_assertions(output: Any, assertions: list[dict]) -> list[dict]:
    """Return per-assertion results. Does not mutate inputs."""
    results = []
    for assertion in assertions:
        path = assertion["path"]
        op = assertion.get("op", "eq")
        expected = assertion.get("value")
        actual = _dig(output, path)
        missing = actual is object()
        if missing:
            ok = False
        elif op == "eq":
            ok = actual == expected
        elif op == "neq":
            ok = actual != expected
        else:
            ok = False
        results.append(
            {
                "path": path,
                "op": op,
                "expected": expected,
                "actual": None if missing else actual,
                "ok": ok,
                "missing": missing,
            }
        )
    return results


def score_output(task: dict, output: Any) -> dict:
    """Score one offline answer against task assertions."""
    assertions = task.get("assertions") or []
    checks = check_assertions(output, assertions)
    all_ok = bool(checks) and all(c["ok"] for c in checks)
    if not checks and task.get("expected") is not None:
        all_ok = output == task["expected"]
        checks = [
            {
                "path": "",
                "op": "eq",
                "expected": task["expected"],
                "actual": output,
                "ok": all_ok,
                "missing": False,
            }
        ]
    return {
        "success": all_ok,
        "assertion_results": checks,
        "failed_assertions": sum(1 for c in checks if not c["ok"]),
        "scorer": task.get("scorer"),
        "synthetic": bool(task.get("synthetic", True)),
    }


def _safe_rate(numerator: int, denominator: int) -> Any:
    if denominator == 0:
        return NA
    return numerator / denominator


def _token_total(run: dict) -> Any:
    """Return numeric total only when metering is known; else None (unknown)."""
    tokens = run.get("tokens")
    if tokens is None:
        return None
    if isinstance(tokens, dict):
        if tokens.get("unknown") or tokens.get("status") == "unknown":
            return None
        total = tokens.get("total")
        if total is None:
            return None
        if isinstance(total, (int, float)):
            return total
        return None
    if isinstance(tokens, (int, float)):
        return tokens
    return None


def summarize_group(runs: list[dict]) -> dict:
    """Aggregate metrics for one group. Unknown tokens stay N/A; never /0."""
    started = len(runs)
    successes = sum(1 for r in runs if r.get("success"))
    first_pass = sum(1 for r in runs if r.get("first_pass"))
    rework_total = sum(int(r.get("rework_rounds") or 0) for r in runs)
    new_failures = sum(int(r.get("new_failed_assertions") or 0) for r in runs)

    known_token_runs = 0
    known_token_sum = 0
    any_unknown = False
    for r in runs:
        t = _token_total(r)
        if t is None:
            any_unknown = True
        else:
            known_token_runs += 1
            known_token_sum += t

    # Coverage among started runs; missing never filled with 0.
    if started == 0:
        token_coverage = NA
    else:
        token_coverage = known_token_runs / started

    if any_unknown or known_token_runs != started:
        total_tokens_known = NA if known_token_runs == 0 and any_unknown else (
            known_token_sum if known_token_runs else NA
        )
        # Spec: incomplete metering → main tokens_per_success is N/A
        tokens_per_success = NA
        total_tokens_report = NA if any_unknown else known_token_sum
    else:
        total_tokens_report = known_token_sum
        total_tokens_known = known_token_sum
        if successes == 0:
            tokens_per_success = NA
        else:
            tokens_per_success = known_token_sum / successes

    # Explicit zero-success / empty group guards (T25).
    success_rate = _safe_rate(successes, started)
    first_pass_rate = _safe_rate(first_pass, started)

    return {
        "started": started,
        "successes": successes,
        "success_rate": success_rate,
        "first_pass": first_pass,
        "first_pass_rate": first_pass_rate,
        "rework_rounds_total": rework_total,
        "new_failed_assertions_total": new_failures,
        "token_coverage": token_coverage,
        "total_tokens": total_tokens_report,
        "total_tokens_known_only": total_tokens_known,
        "tokens_per_success": tokens_per_success,
        "unknown_tokens_present": any_unknown,
    }


def evaluate_runs(runs: list[dict]) -> dict:
    """Group runs by group_id and compute metrics. Preserves N/A semantics."""
    by_group: dict[str, list] = {}
    for run in runs:
        gid = run.get("group_id") or run.get("group") or "?"
        by_group.setdefault(gid, []).append(run)
    groups = {gid: summarize_group(items) for gid, items in sorted(by_group.items())}
    overall = summarize_group(runs)
    return {"groups": groups, "overall": overall, "run_count": len(runs)}


def format_metric(value: Any) -> str:
    if value is NA or value is None:
        return NA
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)
