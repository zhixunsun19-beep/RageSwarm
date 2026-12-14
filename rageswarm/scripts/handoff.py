"""Handoff packet helpers. Does not delete files or revoke accounts."""
from __future__ import annotations

from copy import deepcopy

FIELDS = ("goal", "revision", "files", "completed", "evidence", "tried", "hypothesis", "remaining")


def packet(**kwargs) -> dict:
    """Build a handoff summary with the required keys from state.HANDOFF."""
    missing = [k for k in FIELDS if k not in kwargs]
    if missing:
        raise ValueError("Missing handoff fields: " + ", ".join(missing))
    out = {k: deepcopy(kwargs[k]) for k in FIELDS}
    if not isinstance(out["revision"], str) or not out["revision"].strip():
        raise ValueError("revision required")
    if not isinstance(out["files"], list) or not all(isinstance(f, str) and f.strip() for f in out["files"]):
        raise ValueError("files must be a list of relative path strings")
    for key in ("completed", "evidence", "tried", "remaining"):
        if not isinstance(out[key], list):
            raise ValueError(f"{key} must be a list")
    if not isinstance(out["goal"], str) or not out["goal"].strip():
        raise ValueError("goal required")
    if not isinstance(out["hypothesis"], str) or not out["hypothesis"].strip():
        raise ValueError("hypothesis required")
    return out


def validate_packet(data, *, revision=None, files=None) -> dict:
    """Reject incomplete or stale packets before handoff.requested."""
    row = packet(**{k: data[k] for k in FIELDS if k in data})
    if revision is not None and row["revision"] != revision:
        raise ValueError("packet revision mismatch")
    if files is not None and row["files"] != list(files):
        raise ValueError("packet files mismatch")
    return row


def request_event(task_id, agent_instance_id, revision, summary, *, run_id, event_id,
                  reviewed=True):
    """Compose a handoff.requested event with a validated packet."""
    body = validate_packet(summary, revision=revision, files=summary.get("files"))
    return {
        "event_id": event_id,
        "kind": "handoff.requested",
        "run_id": run_id,
        "task_id": task_id,
        "agent_instance_id": agent_instance_id,
        "revision": revision,
        "reviewed": reviewed is True,
        "packet": body,
    }


def freeze_event(task_id, agent_instance_id, revision, *, run_id, event_id, confirmed=True):
    return {
        "event_id": event_id,
        "kind": "handoff.frozen",
        "run_id": run_id,
        "task_id": task_id,
        "agent_instance_id": agent_instance_id,
        "revision": revision,
        "confirmed": confirmed is True,
    }


def accept_event(task_id, agent_instance_id, successor, revision, *, run_id, event_id,
                 role="Worker"):
    """Accept only after freeze. Successor must be a fresh instance id."""
    if not successor or successor == agent_instance_id:
        raise ValueError("successor must be a new instance")
    return {
        "event_id": event_id,
        "kind": "handoff.accepted",
        "run_id": run_id,
        "task_id": task_id,
        "agent_instance_id": agent_instance_id,
        "revision": revision,
        "successor": successor,
        "role": role,
    }


def summary_for_successor(state, task_id) -> dict:
    """Read-only view of the frozen packet for the next writer."""
    task = state["tasks"][task_id]
    if "packet" not in task:
        raise KeyError("No handoff packet on task")
    history = [{"agent": h["agent"], "tried": h["packet"].get("tried")} for h in task.get("history", [])]
    return {
        "packet": deepcopy(task["packet"]),
        "prior_writers": history,
        "current_agent": task["agent"],
        "status": task["status"],
    }
