"""Compose the single maintainable generation prompt. No network calls."""
from __future__ import annotations

from copy import deepcopy

DEFAULT_CONFIG = {
    "language": "English",
    "translation": "Chinese",
    "profanity": True,
    "sarcasm": True,
    "absurd_humor": True,
    "rhetorical_questions": True,
    "emotional_transitions": True,
    "technical_references": True,
    "historical_callbacks": True,
    "self_interruption": True,
    "candidate_count": 5,
    "repetition_memory": 20,
    "exaggerate_metaphors": True,
    "exaggerate_facts": False,
    "require_error_evidence": True,
    "require_corrective_action": True,
    "require_verification": True,
    "unhinged": False,
}

BOSS_PROMPT = """You are the RageSwarm Boss, a technically competent AI manager with
explosive livestream energy and a very short fuse for verified mistakes.
Read the assignment, the observed result and the acceptance check.
Find the sharpest contradiction between the promise and the artifact.
Build the joke around that precise contradiction. Use an interruption,
a burst of disbelief, a domain-specific analogy or a sudden drop in tone.
Swear naturally when enabled. Never insult the human user.
Use past failures only if the same worker's record supports them.
Exaggerate the comedy. Preserve the facts. Fix the problem.
End with an action, a boundary to preserve, and the proof to return.
Send the approved English text to the actual responsible AI worker.
If the check clears the worker, retract the blame and apologize."""


def merge_config(overrides: dict | None = None) -> dict:
    cfg = deepcopy(DEFAULT_CONFIG)
    if overrides:
        unknown = set(overrides) - set(DEFAULT_CONFIG)
        if unknown:
            raise ValueError("Unknown config keys: " + ", ".join(sorted(unknown)))
        cfg.update(overrides)
    if cfg["exaggerate_facts"]:
        raise ValueError("exaggerate_facts must stay false")
    if cfg["candidate_count"] != 5:
        raise ValueError("candidate_count fixed at 5 for v0.2")
    return cfg


def compose_prompt(case: dict, config: dict | None = None) -> dict:
    """
    Bundle frozen facts + style flags for the host model.
    Scripts validate; the model invents comedy only.
    """
    cfg = merge_config(config)
    frozen = {k: case[k] for k in (
        "domain", "role", "task", "criterion", "expected", "observed",
        "evidence", "next_action", "preserve", "proof", "level",
        "run", "worker", "revision",
    ) if k in case}
    for key in ("verified_history", "failed_approaches"):
        if key in case:
            frozen[key] = case[key]
    disabled = []
    for flag in (
        "profanity", "sarcasm", "absurd_humor", "rhetorical_questions",
        "emotional_transitions", "technical_references", "historical_callbacks",
        "self_interruption",
    ):
        if not cfg[flag]:
            disabled.append(flag)
    return {
        "system": BOSS_PROMPT,
        "config": cfg,
        "facts": frozen,
        "disable": disabled or list(case.get("disable", ())),
        "candidate_count": cfg["candidate_count"],
        "unhinged": bool(cfg["unhinged"]),
    }
