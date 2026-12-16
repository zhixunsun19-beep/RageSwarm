"""Read-only delivery path and SHA-256 helpers. No script execution."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path, PurePosixPath
from typing import Iterable, Mapping

CHUNK = 1024 * 1024


def normalize_relpath(raw: str) -> str:
    """Reject absolute, drive, UNC, parent, and empty paths. Return posix relative."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("artifact path must be a non-empty relative string")
    text = raw.strip().replace("\\", "/")
    if text.startswith("//") or text.startswith("\\\\"):
        raise ValueError(f"artifact path rejects UNC: {raw}")
    if text.startswith("/") or (len(text) >= 2 and text[1] == ":"):
        raise ValueError(f"artifact path rejects absolute/drive: {raw}")
    parts = PurePosixPath(text).parts
    if not parts or any(p in ("", ".", "..") for p in parts):
        raise ValueError(f"artifact path rejects empty or parent segments: {raw}")
    # Preserve original casing in returned path; use casefold only for collision keys.
    return PurePosixPath(*parts).as_posix()


def path_key(raw: str) -> str:
    return normalize_relpath(raw).casefold()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(CHUNK)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def resolve_under(root: Path, rel: str) -> Path:
    """Resolve a relative path under root; refuse link escape and alias collisions."""
    root = root.resolve()
    rel_norm = normalize_relpath(rel)
    candidate = (root / rel_norm).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError(f"artifact path escapes root: {rel_norm}")
    if candidate.exists() and candidate.is_symlink():
        # Allow links only when the final target stays inside root.
        target = candidate.resolve()
        if not target.is_relative_to(root):
            raise ValueError(f"artifact path link escapes root: {rel_norm}")
    return candidate


def validate_manifest(artifacts: Mapping[str, str]) -> dict[str, str]:
    """Normalize relative path -> lowercase hex SHA-256 mapping."""
    if not isinstance(artifacts, Mapping) or not artifacts:
        raise ValueError("artifacts must be a non-empty path->sha256 mapping")
    out: dict[str, str] = {}
    seen: dict[str, str] = {}
    for raw_path, digest in artifacts.items():
        rel = normalize_relpath(raw_path)
        key = rel.casefold()
        if not isinstance(digest, str) or not digest.strip():
            raise ValueError(f"artifacts[{rel!r}] needs non-empty sha256 string")
        hexdigest = digest.strip().lower()
        if len(hexdigest) != 64 or any(c not in "0123456789abcdef" for c in hexdigest):
            raise ValueError(f"artifacts[{rel!r}] needs lowercase hex sha256")
        if key in seen and seen[key] != rel:
            raise ValueError(f"artifact path case collision: {seen[key]!r} vs {rel!r}")
        if key in seen and out[seen[key]] != hexdigest:
            raise ValueError(f"artifact digest conflict for {rel}")
        seen[key] = rel
        out[rel] = hexdigest
    return out


def list_managed_files(root: Path, scopes: Iterable[str]) -> dict[str, str]:
    """Hash ordinary files under declared relative scopes. Report relative keys."""
    root = root.resolve()
    files: dict[str, str] = {}
    seen_keys: dict[str, str] = {}
    for scope in scopes:
        rel_scope = normalize_relpath(scope)
        base = resolve_under(root, rel_scope)
        if not base.exists():
            continue
        if base.is_file():
            candidates = [base]
        elif base.is_dir():
            candidates = sorted(p for p in base.rglob("*") if p.is_file() and not p.is_symlink())
        else:
            continue
        for path in candidates:
            if path.is_symlink():
                continue
            try:
                rel = path.relative_to(root).as_posix()
            except ValueError as exc:
                raise ValueError(f"artifact path escapes root: {path}") from exc
            key = rel.casefold()
            if key in seen_keys and seen_keys[key] != rel:
                raise ValueError(f"artifact path case collision: {seen_keys[key]!r} vs {rel!r}")
            seen_keys[key] = rel
            files[rel] = sha256_file(path)
    return files


def verify_disk_against_manifest(root: Path, expected: Mapping[str, str]) -> list[str]:
    """Compare current bytes to an accepted snapshot. Never backfill history."""
    manifest = validate_manifest(expected)
    errors: list[str] = []
    root = root.resolve()
    for rel, digest in sorted(manifest.items()):
        try:
            path = resolve_under(root, rel)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if not path.is_file() or path.is_symlink():
            errors.append(f"missing artifact: {rel}")
            continue
        actual = sha256_file(path)
        if actual != digest:
            errors.append(f"artifact digest mismatch: {rel}")
    return errors


def unexpected_managed_files(root: Path, scopes: Iterable[str], expected: Mapping[str, str]) -> list[str]:
    """Report extra ordinary files inside managed scopes that are not in the snapshot."""
    expected_keys = {path_key(p) for p in expected}
    extras = []
    for rel in list_managed_files(root, scopes):
        if path_key(rel) not in expected_keys:
            extras.append(f"unexpected managed artifact: {rel}")
    return extras


def snapshot_from_event(event: Mapping) -> dict[str, str] | None:
    artifacts = event.get("artifacts")
    if artifacts is None:
        return None
    return validate_manifest(artifacts)
