"""Project-scoped rules and blinded decisions. Call only from the coordinator."""
import hashlib
import json
import random
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

REQUIRED = "trigger scope exceptions basis positive negative rule".split()
SECRET = re.compile(r"(?i)sk-[a-z0-9_-]{8,}|bearer\s+|(?:password|secret|api[_-]?key)\s*[:=]|\S+@\S+\.\S+")


class Spells:
    """No disk I/O until an approved project-specific path is supplied."""
    def __init__(self, path=None, *, authorized=False):
        if path and not authorized:
            raise PermissionError("Project consent required")
        self.db = sqlite3.connect(str(path) if path else ":memory:")
        self.db.execute("CREATE TABLE IF NOT EXISTS spells (id TEXT, body TEXT, updated TEXT)")

    def view(self):
        rules = {}
        for key, body, updated in self.db.execute("SELECT * FROM spells ORDER BY rowid"):
            if body is None:
                rules.pop(key, None)
            else:
                rules[key] = dict(json.loads(body), updated=updated, id=key)
        return rules

    def amend(self, key, action, value=None, *, authorized=False, source=None):
        if not authorized or source != "owner":
            raise PermissionError("Only direct owner approval")
        if not re.fullmatch(r"[\w.-]{1,80}", key) or SECRET.search(key):
            raise ValueError("Bad rule ID")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            rules = self.view()
            if action == "restore":
                prev = self.db.execute("SELECT body FROM spells WHERE id=? ORDER BY rowid DESC LIMIT 1 OFFSET 1",
                                       (key,)).fetchone()
                if not prev:
                    raise KeyError(key)
                value = json.loads(prev[0]) if prev[0] else None
            elif action == "disable":
                value = dict(rules[key], enabled=False)
            elif action == "delete":
                if key not in rules:
                    raise KeyError(key)
                value = None
            elif action != "save" or not value:
                raise ValueError("Expected save/disable/delete/restore")
            body = None
            if value:
                if not all(isinstance(value.get(k), str) and value[k].strip() for k in REQUIRED):
                    raise ValueError("Incomplete spell")
                row = {k: value[k] for k in REQUIRED}
                row["enabled"] = bool(value.get("enabled", True))
                for other, item in rules.items():
                    if other != key and item["enabled"] and row["enabled"] and all(
                        item[k].casefold().strip() == row[k].casefold().strip() for k in ("trigger", "scope")
                    ):
                        raise ValueError("Resolve duplicate/conflict first")
                body = json.dumps(row, ensure_ascii=False)
                if SECRET.search(body):
                    raise ValueError("Possible sensitive data")
            self.db.execute("INSERT INTO spells VALUES (?,?,?)",
                            (key, body, datetime.now(timezone.utc).isoformat()))
        return self.view().get(key)

    def clear(self, *, authorized=False):
        if not authorized:
            raise PermissionError("Explicit consent needed")
        with self.db:
            self.db.execute("DELETE FROM spells")
        self.db.execute("VACUUM")


def reconcile(root, manifest, allowed):
    """Compare user-approved files to a Bible manifest. Return status, never content."""
    root = Path(root).resolve()
    result = {}
    for name in sorted(set(manifest).intersection(allowed)):
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            raise PermissionError("Outside project")
        if not path.is_file():
            result[name] = "missing"
        elif hashlib.sha256(path.read_bytes()).hexdigest() == manifest[name]:
            result[name] = "matched"
        else:
            result[name] = "conflict"
    return result


class BlindReview:
    """Coordinator keeps this object private. Judges receive only samples."""
    def __init__(self, candidates, baseline, seed=None):
        if len(candidates) < 2 or baseline not in candidates:
            raise ValueError("Need baseline and alternatives")
        self.baseline = baseline
        names = list(candidates)
        random.Random(seed).shuffle(names)
        self._mapping = {f"v{i}": n for i, n in enumerate(names)}
        self.samples = {k: bytes(candidates[n]) for k, n in self._mapping.items()}

    def decide(self, ratings):
        if ratings.keys() != self.samples.keys():
            raise ValueError("Incomplete review")
        eligible = {}
        for label, row in ratings.items():
            if not row.get("reason") or type(row.get("eligible")) is not bool:
                raise ValueError("Supply gate and public rationale")
            if row["eligible"]:
                rank = tuple(row[k] for k in ("correct", "coverage", "regression_free", "maintenance"))
                if not all(type(x) in (int, float) and 0 <= x <= 1 for x in rank):
                    raise ValueError("Expected normalized scores")
                eligible[label] = rank
        top = [self._mapping[k] for k, v in eligible.items() if v == max(eligible.values())]
        winner = self.baseline if self.baseline in top else top[0] if len(top) == 1 else None
        return dict(reasons={k: r["reason"] for k, r in ratings.items()},
                    mapping=dict(self._mapping), winner=winner,
                    status="retest" if winner else "owner" if top else "blocked")

