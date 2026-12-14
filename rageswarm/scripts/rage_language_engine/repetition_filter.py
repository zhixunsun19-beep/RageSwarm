"""Fingerprint recent openings and metaphors. Technical IDs stay out of dedupe."""
from __future__ import annotations

import re
from collections import deque

TECH = re.compile(
    r"(?<![a-z])(?:C\d+|D\d+|v?\d+(?:\.\d+)*(?:%|ms|s)?|[A-F0-9]{8,})(?![a-z])",
    re.I,
)


def normalize_text(text: str) -> str:
    """Drop punctuation, case and elongated vowels for comedy fingerprinting."""
    if not isinstance(text, str):
        raise TypeError("text must be str")
    cleaned = TECH.sub("", text)
    cleaned = re.sub(r"[\W_]+", "", cleaned.casefold())
    return re.sub(r"(.)\1{2,}", r"\1", cleaned)


class FingerprintMemory:
    """Track up to `limit` sent (opening, joke) fingerprints for one worker key."""

    def __init__(self, limit: int = 20):
        if type(limit) is not int or limit < 1:
            raise ValueError("limit must be positive int")
        self.limit = limit
        self._items: deque[tuple[str, str]] = deque(maxlen=limit)

    def remember(self, opening: str, joke: str):
        op, jp = normalize_text(opening), normalize_text(joke)
        if not op and not jp:
            return
        self._items.append((op, jp))

    def conflicts(self, opening: str, joke: str) -> dict:
        op, jp = normalize_text(opening), normalize_text(joke)
        recent = list(self._items)
        open_hit = any(o == op for o, _ in recent[-3:]) if op else False
        joke_hit = any(j == jp for _, j in recent[-5:]) if jp else False
        any_open = any(o == op for o, _ in recent) if op else False
        return {
            "opening_recent3": open_hit,
            "joke_recent5": joke_hit,
            "opening_seen": any_open,
            "blocked": open_hit or joke_hit,
            "fingerprints": (op, jp),
        }

    def accept(self, opening: str, joke: str) -> bool:
        gate = self.conflicts(opening, joke)
        if gate["blocked"]:
            return False
        self.remember(opening, joke)
        return True

    def __len__(self):
        return len(self._items)
