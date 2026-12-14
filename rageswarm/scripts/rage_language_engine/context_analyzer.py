"""Validate roast case inputs before generation. Never invent evidence."""
from __future__ import annotations

REQUIRED = (
    "domain", "role", "task", "criterion", "expected", "observed",
    "evidence", "next_action", "preserve", "proof", "level",
    "run", "worker", "revision",
)
OPTIONAL_LISTS = ("verified_history", "failed_approaches", "disable")


def required_fields():
    return REQUIRED


def _present(value):
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple)):
        return len(value) == 2 and all(isinstance(x, str) and x.strip() for x in value)
    return True


def analyze(case: dict) -> dict:
    """
    Return a structured gate result.
    verified/attributed must be explicit True for generation readiness.
    """
    missing = [k for k in REQUIRED if not _present(case.get(k))]
    unknowns = []
    if case.get("verified") is not True:
        unknowns.append("verified")
    if case.get("attributed") is not True:
        unknowns.append("attributed")
    level = case.get("level")
    if type(level) is not int or not 0 <= level <= 5:
        missing.append("level")
    history = case.get("verified_history") or []
    if history and not isinstance(history, list):
        missing.append("verified_history")
    bad_history = []
    for i, row in enumerate(history):
        if not isinstance(row, dict) or row.get("verified") is not True:
            bad_history.append(i)
    contradiction = None
    if _present(case.get("expected")) and _present(case.get("observed")):
        exp = case["expected"] if isinstance(case["expected"], str) else case["expected"][0]
        obs = case["observed"] if isinstance(case["observed"], str) else case["observed"][0]
        if exp.strip() != obs.strip():
            contradiction = {"expected": exp, "observed": obs}
    ready = not missing and not unknowns and not bad_history and contradiction is not None
    return {
        "ready": ready,
        "missing": missing,
        "needs_investigation": unknowns + ([f"history[{i}]" for i in bad_history]),
        "contradiction": contradiction,
        "domain": case.get("domain"),
        "investigate_only": contradiction is None or bool(unknowns),
    }


def group_clips(clips):
    """Count a verified event once while retaining every source id."""
    groups = {}
    for row in clips:
        source = row["source_id"]
        event = row.get("event_id")
        if not isinstance(source, str) or not source.strip():
            raise ValueError("Missing source id")
        key = ("event", event) if isinstance(event, str) and event.strip() else ("source", source)
        ids = groups.setdefault(key, [])
        if source not in ids:
            ids.append(source)
    return [{"kind": kind, "id": key, "sources": ids} for (kind, key), ids in groups.items()]
