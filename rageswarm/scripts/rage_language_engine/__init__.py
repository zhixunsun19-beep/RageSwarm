"""Deterministic helpers for Rage Language Engine validation and filtering."""
from .context_analyzer import analyze, required_fields
from .emotion_engine import curve, display_level
from .sarcasm_generator import joke_families, screen_candidate
from .prompt_composer import compose_prompt, DEFAULT_CONFIG
from .repetition_filter import FingerprintMemory, normalize_text

__all__ = [
    "analyze", "required_fields", "curve", "display_level",
    "joke_families", "screen_candidate", "compose_prompt", "DEFAULT_CONFIG",
    "FingerprintMemory", "normalize_text",
]
