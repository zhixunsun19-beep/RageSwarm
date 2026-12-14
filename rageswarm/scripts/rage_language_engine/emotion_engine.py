"""Emotional curve helpers. Style only — never mutates performance events."""
from __future__ import annotations

STAGES = (
    "normal",
    "anomaly",
    "question",
    "verify",
    "heat",
    "burst",
    "sarcasm",
    "action",
    "wait",
)

# Short tasks pick a subset; indices map to STAGES.
CURVES = {
    0: ("normal", "action"),
    1: ("question", "action"),
    2: ("anomaly", "sarcasm", "action"),
    3: ("question", "heat", "sarcasm", "action"),
    4: ("burst", "question", "sarcasm", "action"),
    5: ("burst", "heat", "sarcasm", "action", "wait"),
}


def display_level(auto_level: int, *, rage=None, unhinged=False, silent=False,
                  calm=False) -> int:
    """Resolve the performative intensity without changing scored events."""
    if type(auto_level) is not int or not 0 <= auto_level <= 5:
        raise ValueError("auto_level must be 0..5")
    if silent or calm:
        return 0
    if rage is None:
        return 5 if unhinged else auto_level
    if rage == "auto":
        return auto_level
    value = int(rage)
    if not 0 <= value <= 5:
        raise ValueError("rage must be auto|0..5")
    return value


def curve(level: int, *, short=False) -> tuple[str, ...]:
    if type(level) is not int or not 0 <= level <= 5:
        raise ValueError("level must be 0..5")
    steps = CURVES[level]
    if short and len(steps) > 3:
        return steps[:2] + steps[-1:]
    return steps


def after_pass(previous_level: int) -> dict:
    """Praise / cool-down marker after a verified pass."""
    return {"level": 0, "stage": "normal", "prior": previous_level, "mode": "praise"}


def after_retract() -> dict:
    return {"level": 0, "stage": "normal", "mode": "apology"}
