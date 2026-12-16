"""Normalize and validate host event records. Pure helpers, no I/O side effects."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

KINDS = frozenset({
    "task.assigned", "worker.started", "worker.result", "worker.stopped",
    "task.blocked", "task.reopened",
    "review.failed", "review.passed", "review.finding",
    "feedback.generated", "feedback.submitted", "feedback.failed", "feedback.replied",
    "score.changed", "score.reverted",
    "handoff.requested", "handoff.frozen", "handoff.accepted",
    "usage.recorded", "run.started", "run.cancelled", "run.finished",
    "board.meeting", "board.reply", "board.resume",
})

ALIASES = {"run": "run_id", "agent": "agent_instance_id"}

# Legacy timestamp remains readable; new logs should set occurred_at / recorded_at.
TIME_FIELDS = ("occurred_at", "recorded_at", "timestamp")


def normalize(event: dict) -> dict:
    """Map short fixture fields onto the formal protocol names."""
    row = dict(event)
    for short, formal in ALIASES.items():
        if short in row and formal not in row:
            row[formal] = row[short]
    if "kind" not in row and "category" in row and "request_id" in row:
        row["kind"] = "usage.recorded"
    return row


def validate(event: dict) -> dict:
    """Require event_id and a known kind. Return a normalized copy."""
    row = normalize(event)
    eid = row.get("event_id")
    kind = row.get("kind")
    if not isinstance(eid, str) or not eid.strip():
        raise ValueError("Missing event_id")
    if kind not in KINDS:
        raise ValueError(f"Unknown kind: {kind!r}")
    return row


def normalize_stream(events: Iterable[dict]) -> list[dict]:
    return [validate(e) for e in events]


def occurrence_time(event: dict):
    """Return occurred_at when present; never invent it from recorded_at/timestamp."""
    value = event.get("occurred_at")
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{event.get('event_id')}: occurred_at must be ISO-8601 string or omitted")
    return value.strip()


def load_jsonl(path) -> list[dict]:
    """Read one UTF-8 JSON object per non-empty line."""
    text = Path(path).read_text(encoding="utf-8")
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        rows.append(validate(json.loads(line)))
    return rows


def feedback_event(*, run_id, task_id, agent_instance_id, message_id, body_en, body_zh,
                   criterion_id, defect_id, evidence_refs, expected, observed, level,
                   delivery="not_sent", event_id=None, revision=None, attempt=1):
    """Build a feedback.generated record without claiming delivery."""
    return validate({
        "schema_version": 1,
        "event_id": event_id or f"fb-{message_id[:12]}",
        "run_id": run_id,
        "task_id": task_id,
        "agent_instance_id": agent_instance_id,
        "attempt": attempt,
        "revision": revision,
        "kind": "feedback.generated",
        "sender": "boss",
        "recipient": agent_instance_id,
        "criterion_id": criterion_id,
        "defect_id": defect_id,
        "evidence_refs": list(evidence_refs),
        "expected": expected,
        "observed": observed,
        "level": level,
        "message_id": message_id,
        "body_en": body_en,
        "body_zh": body_zh,
        "delivery": delivery,
    })
