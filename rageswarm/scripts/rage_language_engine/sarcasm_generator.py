"""Domain joke scaffolding. Comedy only — never invents numeric evidence."""
from __future__ import annotations

import re

FAMILIES = (
    "occupational_mismatch",
    "personification",
    "ironic_award",
    "scale_contrast",
    "interruption",
)

# Spec §22.3 synthetic templates. Facts must come from the caller.
TEMPLATES = {
    "research": [
        ("Did the scatterplot get a license to run clinical trials?", "correlation_causation"),
        ("When did the accuracy table start moonlighting as a stopwatch?", "metric_swap"),
    ],
    "data": [
        ("Who gave that WHERE clause a chainsaw?", "filter_overkill"),
        ("Did the ID column hire an accountant to repossess leading zeros?", "leading_zero"),
    ],
    "math": [
        ("Did that root get evicted during simplification?", "dropped_root"),
        ("Since when does zero need your permission?", "divide_by_zero"),
    ],
    "translation": [
        ("When did this glossary become a random word generator?", "term_drift"),
        ("Did the umlaut take a paid vacation?", "diacritic"),
    ],
    "programming": [
        ("Did SKIPPED get a promotion to PASSED?", "skip_as_pass"),
        ("Is the retry loop collecting frequent-flyer miles?", "retry_storm"),
    ],
    "general": [
        ("Did the acceptance check join witness protection?", "missing_check"),
        ("Who promoted the bug to team lead?", "bug_family"),
    ],
}

ABUSE = re.compile(r"(?i)\b(you people|kill yourself)\b")
LITERAL = re.compile(r"\d+(?:\.\d+)?%?|\bv?\d+(?:\.\d+)*")


def joke_families():
    return FAMILIES


def screen_candidate(text: str, *, facts: dict | None = None) -> dict:
    """
    Reject candidates that smuggle new numbers/versions or target humans.
    facts may list allowed literal strings (IDs, units already in the case).
    """
    facts = facts or {}
    allowed = set()
    for value in facts.values():
        if isinstance(value, str):
            allowed.update(LITERAL.findall(value))
        elif isinstance(value, (list, tuple)):
            for item in value:
                if isinstance(item, str):
                    allowed.update(LITERAL.findall(item))
    hits = ABUSE.findall(text)
    extra = [h for h in LITERAL.findall(text) if h not in allowed]
    ok = not hits and not extra
    return {"approved": ok, "hits": hits, "extra_literals": extra}


def suggest(domain: str, family: str, object_en: str) -> str:
    """Fill a synthetic template. Caller must verify the contradiction first."""
    if family not in FAMILIES:
        raise ValueError("Unknown joke family")
    pool = TEMPLATES.get(domain, TEMPLATES["general"])
    idx = FAMILIES.index(family) % len(pool)
    line = pool[idx][0]
    if "{0}" in line:
        return line.format(object_en)
    if object_en and object_en.lower() not in line.lower():
        return line.replace("the acceptance check", object_en, 1) if "acceptance check" in line else line
    return line


def five_seeds(domain: str, object_en: str) -> list[dict]:
    """One stub per rhetorical family for host/model screening."""
    out = []
    for family in FAMILIES:
        text = suggest(domain, family, object_en)
        out.append({"family": family, "joke_en": text, "synthetic": True})
    return out
