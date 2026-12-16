"""Share-package generation and privacy scanning (separate concerns)."""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path
from typing import Mapping, Sequence

from .artifacts import sha256_file

# Synthetic patterns only — never embed real usernames.
PRIVACY_PATTERNS = (
    ("windows_user_dir", re.compile(r"(?i)(?:[A-Za-z]:)?[/\\]Users[/\\][^/\\\s\"']+")),
    ("unix_home_dir", re.compile(r"(?i)(?:/home|/Users)/[^/\s\"']+")),
    ("temp_path", re.compile(r"(?i)(?:[/\\](?:tmp|temp|AppData[/\\]Local[/\\]Temp)[/\\]|\$TMPDIR)")),
    ("private_recipe", re.compile(r"(?i)(?:\brecipe\b|\.recipe\b|private\.json|capture_recipes)")),
    ("credential", re.compile(r"(?i)(?:api[_-]?key|secret|password|token|credential|\.env\b|authorization:)")),
    ("git_metadata", re.compile(r"(?i)(?:^|/)\.git(?:/|$)")),
    ("cache_dir", re.compile(r"(?i)(?:__pycache__|\.pytest_cache|\.mypy_cache|node_modules|\.cache)(?:/|$)")),
)

DEFAULT_ALLOWLIST = (
    "events.jsonl",
    "claim.json",
    "RESULT.json",
    "VERSION",
    "README.md",
    "DELIVERY.md",
    "SHA256SUMS.txt",
    "evidence/",
    "checks/",
)


def _as_posix(name: str) -> str:
    return str(name).replace("\\", "/")


def classify_text(text: str, *, entry: str = "") -> list[dict[str, str]]:
    findings = []
    for category, pattern in PRIVACY_PATTERNS:
        if pattern.search(text) or (entry and pattern.search(entry)):
            findings.append({"path": entry or ".", "category": category})
    seen = set()
    out = []
    for row in findings:
        key = (row["path"], row["category"])
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


def scan_bytes(data: bytes, *, entry: str) -> list[dict[str, str]]:
    findings = classify_text(entry, entry=entry)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("utf-8", errors="replace")
    escaped = json.dumps(text)
    findings.extend(classify_text(text, entry=entry))
    findings.extend(classify_text(escaped, entry=entry))
    seen = set()
    out = []
    for row in findings:
        key = (row["path"], row["category"])
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


def scan_tree(root: Path) -> list[dict[str, str]]:
    root = root.resolve()
    findings: list[dict[str, str]] = []
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        findings.extend(scan_bytes(path.read_bytes(), entry=rel))
    return findings


def scan_zip(path: Path) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    with zipfile.ZipFile(path, "r") as zf:
        for info in zf.infolist():
            name = _as_posix(info.filename)
            findings.extend(classify_text(name, entry=name))
            if info.is_dir():
                continue
            findings.extend(scan_bytes(zf.read(info), entry=name))
    seen = set()
    out = []
    for row in findings:
        key = (row["path"], row["category"])
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


def _allowed(rel: str, allowlist: Sequence[str]) -> bool:
    rel = _as_posix(rel)
    for rule in allowlist:
        rule = _as_posix(rule)
        if rule.endswith("/"):
            if rel == rule[:-1] or rel.startswith(rule):
                return True
        elif rel == rule:
            return True
    return False


def pack_share(
    source_root: Path,
    output_zip: Path,
    *,
    allowlist: Sequence[str] = DEFAULT_ALLOWLIST,
    aliases: Mapping[str, str] | None = None,
) -> dict:
    """Copy allowlisted files into a share zip, then privacy-scan the result.

    Generation and scanning stay separate steps; a failed scan blocks sharing.
    """
    source_root = source_root.resolve()
    selected: list[tuple[str, Path]] = []
    for path in sorted(p for p in source_root.rglob("*") if p.is_file()):
        rel = path.relative_to(source_root).as_posix()
        if _allowed(rel, allowlist):
            selected.append((rel, path))
    if not selected:
        raise ValueError("share pack selected no files")

    output_zip = Path(output_zip)
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    original_hashes = {rel: sha256_file(path) for rel, path in selected}
    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, path in selected:
            data = path.read_bytes()
            if aliases:
                try:
                    text = data.decode("utf-8")
                except UnicodeDecodeError:
                    pass
                else:
                    for old, new in aliases.items():
                        text = text.replace(str(old), str(new))
                    data = text.encode("utf-8")
            zf.writestr(rel, data)

    findings = scan_zip(output_zip)
    share_hashes = {}
    with zipfile.ZipFile(output_zip, "r") as zf:
        for name in zf.namelist():
            if name.endswith("/"):
                continue
            share_hashes[_as_posix(name)] = hashlib.sha256(zf.read(name)).hexdigest()

    report = {
        "status": "PASS" if not findings else "BLOCKED",
        "entries": sorted(share_hashes),
        "findings": findings,
        "original_hashes": original_hashes,
        "share_hashes": share_hashes,
        "shared": not findings,
    }
    if findings:
        output_zip.unlink(missing_ok=True)
    return report


def redact_tree(source_root: Path, dest_root: Path, *, aliases: Mapping[str, str]) -> None:
    """Write a redacted share copy. Source tree remains untouched."""
    source_root = source_root.resolve()
    dest_root = Path(dest_root)
    dest_root.mkdir(parents=True, exist_ok=True)
    for path in sorted(p for p in source_root.rglob("*") if p.is_file()):
        rel = path.relative_to(source_root)
        target = dest_root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        data = path.read_bytes()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            target.write_bytes(data)
            continue
        for old, new in aliases.items():
            text = text.replace(str(old), str(new))
        text = re.sub(r"(?i)[A-Za-z]:[/\\]Users[/\\][^/\\\s\"']+", "<redacted-win-user>", text)
        text = re.sub(r"(?i)/(?:home|Users)/[^/\s\"']+", "<redacted-unix-home>", text)
        text = re.sub(r"(?i)[A-Za-z]:[/\\].*?[/\\]Temp[/\\][^\s\"']*", "<redacted-temp>", text)
        text = re.sub(r"(?i)(?:/var)?/tmp/[^\s\"']*", "<redacted-temp>", text)
        text = re.sub(
            r"(?i)(?:api[_-]?key|secret|password|token|credential)\s*[:=]\s*\S+",
            "<redacted-secret>",
            text,
        )
        text = re.sub(
            r"(?i)\b(?:api[_-]?key|secret|password|token|credential|authorization)\b",
            "redacted",
            text,
        )
        target.write_text(text, encoding="utf-8")
