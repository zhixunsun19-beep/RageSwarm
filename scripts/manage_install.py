"""Conservative per-client installation. Never delete a prior installation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile

MARK = ".rageswarm-inventory.json"
SOURCE = Path(__file__).resolve().parents[1] / "rageswarm"


def check_path(path):
    for p in (*reversed(path.parents), path):
        if p.name.lower().startswith("xqc") or p.name == "..":
            raise ValueError(f"Forbidden path: {p}")
        try:
            st = p.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & 1024:
            raise ValueError(f"Link or junction: {p}")


def inventory(root):
    files = {}
    for p in root.rglob("*"):
        check_path(p)
        rel = p.relative_to(root)
        if p.is_dir():
            continue
        if not p.is_file():
            raise ValueError(f"Unsupported file: {p}")
        if rel.as_posix() == MARK or "__pycache__" in rel.parts or p.suffix == ".pyc":
            continue
        files[rel.as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    if "SKILL.md" not in files:
        raise ValueError(f"Missing SKILL.md in {root}")
    return files


def inspect_target(target):
    check_path(target)
    if not target.exists():
        return None
    marker = target / MARK
    check_path(marker)
    if not marker.is_file():
        raise ValueError(f"Unmanaged directory: {target}")
    meta = json.loads(marker.read_text(encoding="utf-8-sig"))
    files = meta.get("files") if isinstance(meta, dict) else None
    if not isinstance(files, dict) or not files:
        raise ValueError(f"Invalid inventory: {marker}")
    actual = inventory(target)
    expected = {k: str(v).lower() for k, v in files.items()}
    diff = [k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k)]
    if diff:
        raise ValueError(f"Preserve local changes in {target}: {sorted(diff)}")
    return actual


def manage(home, clients, action, dry=False, source=SOURCE):
    if not home.is_absolute() or not clients or action not in ("install", "uninstall"):
        raise ValueError("Invalid home, selection or action")
    plan = {}
    for client in clients:
        if client not in (".codex", ".cursor"):
            raise ValueError("Invalid client")
        target = home / client / "skills" / "rageswarm"
        plan[target] = inspect_target(target)
    expected = inventory(source) if action == "install" else None
    for target, old in plan.items():
        if old is None and action == "uninstall":
            print("Absent:", target)
            continue
        if dry:
            print("DryRun:", action, target)
            continue
        # Stage outside the discovery tree. A failed rename leaves a recoverable copy.
        target.parent.mkdir(parents=True, exist_ok=True)
        check_path(target)
        work = Path(tempfile.mkdtemp(prefix="rageswarm-backup-", dir=target.parent.parent))
        stage, backup = work / "new", work / "previous"
        if expected:
            for name in expected:
                dst = stage / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source / name, dst)
            if inventory(stage) != expected:
                raise ValueError("Staged files differ from source")
            (stage / MARK).write_text(json.dumps({"files": expected, "version": 1}), encoding="utf8")
            inspect_target(stage)
        if inspect_target(target) != old:
            raise ValueError(f"Target changed during preparation: {target}")
        if old is not None:
            target.rename(backup)
            print("Previous installation retained:", backup)
        try:
            if expected:
                stage.rename(target)
        except OSError:
            if backup.exists() and not os.path.lexists(target):
                backup.rename(target)
            raise
        if old is None:
            work.rmdir()
        print(action, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["install", "uninstall"])
    parser.add_argument("--dry-run", action="store_true")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--codex-only", action="store_true")
    group.add_argument("--cursor-only", action="store_true")
    args = parser.parse_args()
    clients = [c for c, skip in ((".codex", args.cursor_only), (".cursor", args.codex_only)) if not skip]
    try:
        manage(Path.home(), clients, args.action, args.dry_run)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
