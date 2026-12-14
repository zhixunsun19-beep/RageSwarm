#!/usr/bin/env python3
"""Validate the RageSwarm skill tree before install or packaging."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "rageswarm"

REQUIRED = [
    "SKILL.md",
    "agents/openai.yaml",
    "references/protocol.md",
    "references/team.md",
    "references/ENGINE.md",
    "references/STATE.md",
    "scripts/engine.py",
    "scripts/state.py",
    "scripts/tokens.py",
    "scripts/host.py",
]


def fail(msg: str) -> None:
    print(f"validate_skill: ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def check_no_xqc_paths() -> None:
    for p in SKILL.rglob("*"):
        name = p.name.casefold()
        if name.startswith("xqc"):
            fail(f"skill tree must not contain xqc* path: {p}")


def check_python(path: Path) -> None:
    src = path.read_text(encoding="utf-8")
    try:
        ast.parse(src, filename=str(path))
    except SyntaxError as exc:
        fail(f"syntax error in {path}: {exc}")


def main() -> None:
    if not SKILL.is_dir():
        fail(f"missing skill dir: {SKILL}")
    missing = [r for r in REQUIRED if not (SKILL / r).is_file()]
    if missing:
        fail("missing required files:\n  - " + "\n  - ".join(missing))
    check_no_xqc_paths()
    for py in (SKILL / "scripts").glob("*.py"):
        check_python(py)
    skill_text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    if "$rageswarm" not in skill_text:
        fail("SKILL.md missing $rageswarm trigger mention")
    if "Budget Manager" in skill_text and "No Budget" not in skill_text:
        # soft: warn only if it looks like a feature claim
        print("validate_skill: WARN: SKILL.md mentions Budget Manager")
    print("validate_skill: ok")
    print(f"  root: {SKILL}")
    print(f"  files checked: {len(REQUIRED)} required + scripts/*.py")


if __name__ == "__main__":
    main()
