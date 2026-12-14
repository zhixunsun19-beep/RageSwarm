#!/usr/bin/env python3
"""Build platform docs packs under dist/. Never overwrites user AGENTS.md."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
SKILL = ROOT / "rageswarm"

# Module manifest: name + aliases must be unique across the list.
MODULES: list[dict] = [
    {
        "name": "rageswarm",
        "aliases": ["$rageswarm", "rageswarm"],
        "trigger": "explicit $rageswarm or RageSwarm mode request",
        "body": "rageswarm/SKILL.md",
        "deps": [
            "rageswarm/references/protocol.md",
            "rageswarm/references/team.md",
            "rageswarm/references/ENGINE.md",
            "rageswarm/references/STATE.md",
            "rageswarm/scripts/engine.py",
            "rageswarm/scripts/state.py",
            "rageswarm/scripts/tokens.py",
            "rageswarm/scripts/host.py",
        ],
        "hosts": ["codex", "cursor", "claude"],
        "version": "0.2.0",
    },
    {
        "name": "protocol",
        "aliases": ["rageswarm-protocol"],
        "trigger": "read when assigning, reviewing, or metering",
        "body": "rageswarm/references/protocol.md",
        "deps": [],
        "hosts": ["codex", "cursor", "claude"],
        "version": "0.2.0",
    },
    {
        "name": "team",
        "aliases": ["rageswarm-team"],
        "trigger": "active run commands and roles",
        "body": "rageswarm/references/team.md",
        "deps": [],
        "hosts": ["codex", "cursor", "claude"],
        "version": "0.2.0",
    },
]


FORBIDDEN_WRITE_NAMES = {"AGENTS.md", "agents.md"}


def fail(msg: str) -> None:
    print(f"build_docs: ERROR: {msg}", file=sys.stderr)
    raise SystemExit(1)


def validate_manifest(modules: list[dict]) -> None:
    seen_names: set[str] = set()
    seen_aliases: dict[str, str] = {}
    for mod in modules:
        name = mod["name"]
        if name in seen_names:
            fail(f"duplicate module name: {name}")
        seen_names.add(name)
        for alias in mod.get("aliases", []):
            key = alias.casefold()
            if key in seen_aliases:
                fail(
                    f"duplicate alias {alias!r} on {name} "
                    f"(already used by {seen_aliases[key]})"
                )
            seen_aliases[key] = name
        body = ROOT / mod["body"]
        if not body.is_file():
            fail(f"missing body for {name}: {mod['body']}")
        for dep in mod.get("deps", []):
            if not (ROOT / dep).exists():
                fail(f"missing dep for {name}: {dep}")


def assert_safe_dest(path: Path) -> None:
    if path.name in FORBIDDEN_WRITE_NAMES:
        fail(f"refusing to write {path} (user config protected)")
    # Never write outside dist/
    try:
        path.resolve().relative_to(DIST.resolve())
    except ValueError:
        fail(f"refusing write outside dist/: {path}")


def copy_skill_tree(dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    assert_safe_dest(dest / ".keep")
    # Flatten-friendly copy of installable skill contents
    for src in SKILL.rglob("*"):
        if src.is_dir():
            continue
        if "__pycache__" in src.parts or src.suffix == ".pyc":
            continue
        rel = src.relative_to(SKILL)
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        assert_safe_dest(out)
        shutil.copy2(src, out)


def write_text(path: Path, text: str) -> None:
    assert_safe_dest(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build_codex() -> None:
    out = DIST / "codex" / "rageswarm"
    copy_skill_tree(out)
    index = {
        "skill": "rageswarm",
        "version": MODULES[0]["version"],
        "status": "generated",
        "modules": [
            {"name": m["name"], "aliases": m["aliases"], "body": m["body"]}
            for m in MODULES
        ],
        "note": "Install via install.ps1/install.sh; do not merge into AGENTS.md",
    }
    write_text(DIST / "codex" / "index.json", json.dumps(index, indent=2) + "\n")
    write_text(
        DIST / "codex" / "README.md",
        "# RageSwarm Codex pack\n\n"
        "Generated skill tree under `rageswarm/`.\n"
        "Use project `install.ps1` / `install.sh` to copy into "
        "`~/.codex/skills/rageswarm`.\n"
        "This builder never writes user `AGENTS.md`.\n",
    )


def build_cursor() -> None:
    out = DIST / "cursor"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    write_text(
        out / "rageswarm.md",
        "# RageSwarm (Cursor)\n\n"
        "Trigger only on explicit `$rageswarm` or RageSwarm mode.\n\n"
        "## Install\n\n"
        "Copy the skill with `install.ps1` / `install.sh` into "
        "`~/.cursor/skills/rageswarm`.\n\n"
        "## Task adapter\n\n"
        "See `adapters/cursor_task.py` and `adapters/capabilities.md`.\n"
        "Do not treat fixture replay as live multi-agent proof.\n\n"
        "## Protected paths\n\n"
        "- Never overwrite user `AGENTS.md`\n"
        "- Never touch `xqc*` skill directories\n",
    )
    write_text(
        out / "RULES_SNIPPET.md",
        "# Optional Cursor rule snippet (manual paste only)\n\n"
        "```text\n"
        "When the user starts a message with $rageswarm or explicitly asks for\n"
        "RageSwarm mode, follow the installed rageswarm skill. Do not activate\n"
        "from quoted examples. Preserve any $xqc skill. No Budget Manager.\n"
        "```\n\n"
        "Status: **generated** — not auto-injected into the user's rules.\n",
    )
    # Explicitly do NOT create AGENTS.md
    copy_skill_tree(out / "skill" / "rageswarm")


def build_claude() -> None:
    out = DIST / "claude"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    write_text(
        out / "CLAUDE_ADAPTER.md",
        "# RageSwarm · Claude Code adapter notes\n\n"
        "Status: **generated / unsupported as a native plugin**.\n\n"
        "Paste or load `SKILL.md` manually if desired. There is no claimed\n"
        "Claude Code marketplace install in this release candidate.\n\n"
        "## Limits\n\n"
        "- No guaranteed Task/spawn bridge\n"
        "- Token fields default to N/A unless the host exposes them\n"
        "- Solo + self-check is the honest degradation path\n",
    )
    copy_skill_tree(out / "rageswarm")


def build_spellbook() -> None:
    parts = [
        "# RageSwarm SPELLBOOK\n",
        "\nGenerated by `scripts/build_docs.py`. Modules listed below.\n",
        "\nUnofficial project. Not affiliated with xQc.\n",
    ]
    for mod in MODULES:
        body = (ROOT / mod["body"]).read_text(encoding="utf-8")
        parts.append(f"\n\n---\n\n## Module: {mod['name']}\n\n")
        parts.append(f"- aliases: {', '.join(mod['aliases'])}\n")
        parts.append(f"- trigger: {mod['trigger']}\n")
        parts.append(f"- version: {mod['version']}\n\n")
        parts.append(body)
        if not body.endswith("\n"):
            parts.append("\n")
    write_text(DIST / "SPELLBOOK.md", "".join(parts))


def fingerprint_tree(path: Path) -> str:
    h = hashlib.sha256()
    if not path.exists():
        return h.hexdigest()
    files = sorted(p for p in path.rglob("*") if p.is_file())
    for f in files:
        rel = f.relative_to(path).as_posix().encode()
        h.update(rel)
        h.update(b"\0")
        h.update(f.read_bytes())
    return h.hexdigest()


def build_once() -> str:
    DIST.mkdir(parents=True, exist_ok=True)
    # Refuse to create AGENTS.md anywhere under dist
    for bad in DIST.rglob("AGENTS.md"):
        fail(f"refusing existing forbidden file: {bad}")
    build_codex()
    build_cursor()
    build_claude()
    build_spellbook()
    manifest = {
        "modules": MODULES,
        "outputs": [
            "dist/codex/",
            "dist/cursor/",
            "dist/claude/",
            "dist/SPELLBOOK.md",
        ],
        "protects": ["AGENTS.md", "xqc*"],
    }
    write_text(DIST / "build-manifest.json", json.dumps(manifest, indent=2) + "\n")
    return fingerprint_tree(DIST)


def main() -> None:
    validate_manifest(MODULES)
    first = build_once()
    second = build_once()
    if first != second:
        fail("non-deterministic build: two consecutive fingerprints differ")
    print("build_docs: ok")
    print(f"  dist fingerprint: {first}")
    for rel in (
        "codex/index.json",
        "cursor/rageswarm.md",
        "claude/CLAUDE_ADAPTER.md",
        "SPELLBOOK.md",
        "build-manifest.json",
    ):
        print(f"  wrote dist/{rel}")


if __name__ == "__main__":
    main()
