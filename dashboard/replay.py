"""Load JSONL sample/live events and compute dashboard state via state.replay."""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rageswarm.scripts.state import replay as state_replay  # noqa: E402

DATA_DIR = Path(__file__).resolve().parent / "data"
DEFAULT_SAMPLE = DATA_DIR / "sample_events.jsonl"

TEXT_KEYS = (
    "body_en",
    "body_zh",
    "expected",
    "observed",
    "reason",
    "next_action",
    "report",
    "message",
)


def project_root() -> Path:
    return ROOT


def load_jsonl(path: Path | str) -> list[dict[str, Any]]:
    """Load one JSON object per non-empty line. Synthetic fixtures only."""
    events: list[dict[str, Any]] = []
    text = Path(path).read_text(encoding="utf-8")
    for line_no, line in enumerate(text.splitlines(), start=1):
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSONL at {path}:{line_no}: {exc}") from exc
        if not isinstance(obj, dict):
            raise ValueError(f"Expected object at {path}:{line_no}")
        events.append(obj)
    return events


def escape_value(value: Any) -> Any:
    """Escape string fields so event text is never executed as markup/script."""
    if isinstance(value, str):
        return html.escape(value, quote=True)
    if isinstance(value, list):
        return [escape_value(item) for item in value]
    if isinstance(value, dict):
        return {k: escape_value(v) for k, v in value.items()}
    return value


def sanitize_event(event: dict[str, Any]) -> dict[str, Any]:
    """Escape user/event text fields once; never execute event bodies."""
    out = dict(event)
    for key in TEXT_KEYS:
        if key in out:
            out[key] = escape_value(out[key])
    for key, value in list(out.items()):
        if key in TEXT_KEYS:
            continue
        if isinstance(value, str) and ("<" in value or ">" in value):
            out[key] = html.escape(value, quote=True)
    return out


def sanitize_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [sanitize_event(e) for e in events]


def compute_state(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Deterministic replay through the trusted state reducer."""
    return state_replay(events)


def overview_from_state(state: dict[str, Any]) -> dict[str, Any]:
    usage = state.get("usage") or {}
    return {
        "passed": state.get("passed"),
        "total": state.get("total"),
        "active": list(state.get("active") or []),
        "handed_off": list(state.get("handed_off") or []),
        # reworks: historical verified failure ticket count (unchanged meaning).
        "reworks": state.get("reworks"),
        "clarification_followups": state.get("clarification_followups", 0),
        "revision_updates": state.get("revision_updates", 0),
        "attributed_reworks": state.get("attributed_reworks", 0),
        "penalties": state.get("penalties", 0),
        "pending_attribution": list(state.get("pending_attribution") or []),
        "first_rate": state.get("first_rate"),
        "level": state.get("level"),
        "paused": bool(state.get("paused")),
        "stopped": bool(state.get("stopped")),
        "token_total": usage.get("total"),
        "token_known": usage.get("known"),
        "token_source": usage.get("source"),
    }


def build_dashboard(
    path: Path | str | None = None,
    *,
    sample: bool = True,
) -> dict[str, Any]:
    """Full dashboard payload for /api/state."""
    events_path = Path(path) if path else DEFAULT_SAMPLE
    events = load_jsonl(events_path)
    state = compute_state(events)
    safe_events = sanitize_events(list(state.get("events") or events))
    return {
        "mode": "sample" if sample else "live",
        "sample": bool(sample),
        "badge": {
            "en": "SAMPLE REPLAY",
            "zh": "样例回放",
        },
        "controls": {
            "pause_enabled": False if sample else True,
            "stop_enabled": False if sample else True,
            "dispatch_enabled": False if sample else True,
            "reason": (
                "Sample replay has no live dispatch host. Pause/stop stay disabled."
                if sample
                else None
            ),
            "reason_zh": (
                "样例回放没有真实派单宿主，暂停与停止保持禁用。"
                if sample
                else None
            ),
        },
        "source_path": str(events_path.as_posix()),
        "synthetic": True if sample else False,
        "overview": overview_from_state(state),
        "agents": state.get("agents") or {},
        "tasks": state.get("tasks") or {},
        "ignored": state.get("ignored") or {},
        "apologies": state.get("apologies") or {},
        "corrections": state.get("corrections") or [],
        "usage": state.get("usage") or {},
        "meeting": state.get("meeting") or {},
        "events": safe_events,
        "event_count": len(safe_events),
        "raw_event_count": len(events),
    }
