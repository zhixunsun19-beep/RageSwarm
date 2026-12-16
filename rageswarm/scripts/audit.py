"""Read-only event ledger audit. No host calls or external evidence execution.

Modes:
- Default ledger audit: event consistency for status/passed/total/tasks.
- Optional claim.revisions check whenever the claim declares versions.
- Strict delivery (--verify-delivery): revisions + independent claim + disk bytes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .artifacts import (
    unexpected_managed_files,
    validate_manifest,
    verify_disk_against_manifest,
)
from .events import normalize_stream
from .state import replay

ALLOWED_CLAIM_KEYS = frozenset({
    "status", "passed", "total", "finished", "active", "released",
    "pending_stop", "pending_attribution", "ignored", "stopped", "handed_off",
    "tasks", "scores", "missing", "errors", "revisions", "metadata",
    "ledger_status", "delivery_status", "artifacts", "result_event_ids",
    "clarification_followups", "revision_updates", "attributed_reworks",
    "penalties", "pending_recheck",
})

REVISION_TYPOS = frozenset({"revisons", "revision", "revs", "versions", "version"})

# Declared counters must match ledger values and types when present. Legacy claims may omit them.
CLAIM_COUNTER_FIELDS = (
    "clarification_followups",
    "revision_updates",
    "attributed_reworks",
    "penalties",
)


def accepted_revisions(state) -> dict[str, str | None]:
    """Map task_id -> last accepted worker.result revision (None if undelivered)."""
    out = {}
    for tid, task in state["tasks"].items():
        if task.get("result_event_id"):
            out[tid] = task.get("revision")
        else:
            out[tid] = None
    return out


def accepted_artifacts(state) -> dict[str, dict]:
    out = {}
    for tid, task in state["tasks"].items():
        if task.get("artifacts"):
            out[tid] = {
                "revision": task.get("revision"),
                "result_event_id": task.get("result_event_id"),
                "artifacts": dict(task["artifacts"]),
                "files": list(task.get("files") or []),
            }
    return out


def _diagnose_claim_keys(claim: dict) -> list[str]:
    errors = []
    for key in claim:
        if key in ALLOWED_CLAIM_KEYS:
            continue
        if key in REVISION_TYPOS:
            errors.append(
                f"unknown claim field {key!r}; did you mean revisions? "
                "put extensions under metadata"
            )
        else:
            errors.append(
                f"unknown claim field {key!r}; put extensions under metadata"
            )
    return errors


def _check_revisions_claim(claim_revisions, actual: dict[str, str | None]) -> list[str]:
    errors = []
    if not isinstance(claim_revisions, dict):
        return ["claim revisions must be an object of task_id -> non-empty string"]
    claimed_tasks = set(claim_revisions)
    actual_delivered = {tid for tid, rev in actual.items() if rev is not None}
    missing_tasks = sorted(actual_delivered - claimed_tasks)
    extra_tasks = sorted(claimed_tasks - set(actual))
    if missing_tasks:
        errors.append(
            "revisions missing tasks from claim: " + ", ".join(missing_tasks)
        )
    if extra_tasks:
        errors.append(
            "revisions unknown tasks in claim: " + ", ".join(extra_tasks)
        )
    # Undelivered tasks present in both sets still need an explicit diagnosis.
    for tid in sorted(set(actual) | claimed_tasks):
        claimed = claim_revisions.get(tid, "__missing__")
        expected = actual.get(tid)
        if tid not in claim_revisions:
            continue
        if not isinstance(claimed, str) or not claimed.strip():
            errors.append(
                f"revisions task_id={tid}: expected non-empty string version, "
                f"got {claimed!r} from claim"
            )
            continue
        if expected is None:
            errors.append(
                f"revisions task_id={tid}: claim={claimed!r} but task has no "
                "accepted worker.result"
            )
            continue
        if claimed != expected:
            errors.append(
                f"revisions task_id={tid}: claim={claimed!r} ledger={expected!r}"
            )
    return errors


def _check_claim_counters(claim: dict, result: dict) -> list[str]:
    errors = []
    for field in CLAIM_COUNTER_FIELDS:
        if field not in claim:
            continue
        claimed = claim[field]
        actual = result.get(field, 0)
        if type(claimed) is not int or claimed != actual:
            errors.append(
                f"claim.{field}: claim={claimed!r} ledger={actual!r}"
            )
    return errors


def _check_result_event_ids_claim(claim_ids, actual: dict[str, str]) -> list[str]:
    errors = []
    if not isinstance(claim_ids, dict):
        return ["claim.result_event_ids must be an object of task_id -> event_id string"]
    for tid in sorted(set(claim_ids) | set(actual)):
        if tid not in claim_ids:
            errors.append(f"claim.result_event_ids missing task_id={tid}")
            continue
        claimed = claim_ids[tid]
        expected = actual.get(tid)
        if not isinstance(claimed, str) or not claimed.strip():
            errors.append(
                f"claim.result_event_ids.{tid}: expected non-empty string, got {claimed!r}"
            )
            continue
        if expected is None:
            errors.append(
                f"claim.result_event_ids.{tid}: claim={claimed!r} but ledger has no accepted result"
            )
            continue
        if claimed != expected:
            errors.append(
                f"claim.result_event_ids.{tid}: claim={claimed!r} ledger={expected!r}"
            )
    return errors


def audit(events, claim=None, *, verify_delivery=False, artifact_root=None):
    state = replay(normalize_stream(events))
    tasks = state["tasks"]
    missing = {tid: [c for c in t["criteria"] if c not in t["passed"]]
               for tid, t in tasks.items() if t["status"] != "passed"}
    pending_recheck = list(state.get("pending_recheck") or [
        tid for tid, t in tasks.items() if t.get("pending_recheck")
    ])
    errors = []
    if not state["started"]:
        errors.append("missing run.started")
    if not state["finished"]:
        errors.append("no accepted run.finished")
    if pending_recheck:
        errors.append("pending recheck: " + ", ".join(pending_recheck))
    for event in state["events"]:
        if event.get("score_kind") == "fixture_test" or event["kind"] != "task.assigned":
            continue
        rules = event.get("criteria_text")
        criteria = event.get("criteria")
        if (not isinstance(criteria, list) or not criteria or not isinstance(rules, dict)
                or not all(isinstance(c, str) and c.strip() and
                           isinstance(rules.get(c), str) and rules[c].strip() for c in criteria)):
            errors.append(event["event_id"] + ": missing frozen criteria or criteria_text")
    if any(not e.get("run_id") for e in state["events"]):
        errors.append("missing run_id")
    harmless = {"duplicate review", "duplicate result", "fixture excluded", "retracted"}
    for key, reason in state["ignored"].items():
        if reason not in harmless:
            errors.append(f"{key}: {reason}")
    if missing:
        errors.append("outstanding criteria")

    revisions = accepted_revisions(state)
    artifact_index = accepted_artifacts(state)

    result = {k: state[k] for k in ("passed", "total", "finished", "active", "released",
              "pending_stop", "pending_attribution", "ignored", "stopped", "handed_off")}
    result.update(
        missing=missing,
        tasks={k: t["status"] for k, t in tasks.items()},
        scores={k: t["score"] for k, t in state["agents"].items()},
        revisions={k: v for k, v in revisions.items() if v is not None},
        clarification_followups=state.get("clarification_followups", 0),
        revision_updates=state.get("revision_updates", 0),
        attributed_reworks=state.get("attributed_reworks", 0),
        penalties=state.get("penalties", 0),
        pending_recheck=pending_recheck,
    )
    ledger_ok = not errors
    result["ledger_status"] = "PASS" if ledger_ok else "INCOMPLETE"
    result["status"] = result["ledger_status"]
    result["delivery_status"] = "UNVERIFIED"

    claim_errors = []
    if claim is not None:
        required = {"status", "passed", "total", "tasks"}
        if not isinstance(claim, dict) or not required.issubset(claim):
            claim_errors.append("claim requires status, passed, total, tasks")
        else:
            claim_errors.extend(_diagnose_claim_keys(claim))
            comparable = {
                k: result[k] for k in result.keys() & claim.keys()
                if k not in {
                    "revisions", "metadata", "ledger_status", "delivery_status",
                    "artifacts", "result_event_ids", "errors",
                    *CLAIM_COUNTER_FIELDS,
                }
            }
            for key, value in comparable.items():
                if json.dumps(value, sort_keys=True) != json.dumps(claim[key], sort_keys=True):
                    claim_errors.append("claim mismatch: " + key)
            claim_errors.extend(_check_claim_counters(claim, result))
            if "revisions" in claim:
                claim_errors.extend(_check_revisions_claim(claim["revisions"], revisions))
            elif verify_delivery:
                claim_errors.append("strict delivery requires claim.revisions")
            if "result_event_ids" in claim:
                actual_ids = {
                    tid: meta["result_event_id"] for tid, meta in artifact_index.items()
                }
                claim_errors.extend(
                    _check_result_event_ids_claim(claim["result_event_ids"], actual_ids)
                )

    delivery_errors = []
    if verify_delivery:
        if artifact_root is None:
            delivery_errors.append("strict delivery requires --artifact-root")
        if claim is None:
            delivery_errors.append("strict delivery requires independent --claim")
        else:
            claim_revisions = claim.get("revisions")
            if "revisions" not in claim:
                delivery_errors.append("strict delivery requires claim.revisions")
            elif not isinstance(claim_revisions, dict):
                delivery_errors.append(
                    "claim.revisions must be an object of task_id -> non-empty string"
                )
            claim_artifacts = claim.get("artifacts")
            if not isinstance(claim_artifacts, dict) or not claim_artifacts:
                delivery_errors.append(
                    "strict delivery requires claim.artifacts task manifests"
                )
            elif isinstance(claim_revisions, dict):
                extra_artifact_tasks = sorted(set(claim_artifacts) - set(tasks))
                if extra_artifact_tasks:
                    delivery_errors.append(
                        "artifacts unknown tasks in claim: "
                        + ", ".join(extra_artifact_tasks)
                    )
                root = Path(artifact_root)
                for tid, expected_rev in claim_revisions.items():
                    task = tasks.get(tid)
                    if not task:
                        delivery_errors.append(f"artifacts task_id={tid}: unknown task")
                        continue
                    if task.get("pending_recheck"):
                        delivery_errors.append(
                            f"artifacts task_id={tid}: pending recheck blocks delivery"
                        )
                    entry = claim_artifacts.get(tid)
                    if not isinstance(entry, dict):
                        delivery_errors.append(
                            f"artifacts task_id={tid}: need object with artifacts map"
                        )
                        continue
                    if entry.get("revision") != expected_rev:
                        delivery_errors.append(
                            f"artifacts task_id={tid}: claim revision "
                            f"{entry.get('revision')!r} != revisions[{tid}]={expected_rev!r}"
                        )
                    accepted = artifact_index.get(tid)
                    if not accepted:
                        delivery_errors.append(
                            f"artifacts task_id={tid}: ledger has no accepted artifact snapshot"
                        )
                        continue
                    try:
                        claimed_manifest = validate_manifest(entry.get("artifacts") or {})
                    except ValueError as exc:
                        delivery_errors.append(f"artifacts task_id={tid}: {exc}")
                        continue
                    if claimed_manifest != accepted["artifacts"]:
                        delivery_errors.append(
                            f"artifacts task_id={tid}: claim snapshot != accepted "
                            f"result_event_id={accepted['result_event_id']}"
                        )
                        continue
                    delivery_errors.extend(
                        verify_disk_against_manifest(root, claimed_manifest)
                    )
                    delivery_errors.extend(
                        unexpected_managed_files(
                            root, task.get("files") or [], claimed_manifest
                        )
                    )
                    # Cite accepted result without re-hashing into history.
                    if entry.get("result_event_id") and entry.get("result_event_id") != accepted["result_event_id"]:
                        delivery_errors.append(
                            f"artifacts task_id={tid}: result_event_id mismatch "
                            f"claim={entry.get('result_event_id')!r} "
                            f"ledger={accepted['result_event_id']!r}"
                        )
        if not artifact_index and not delivery_errors:
            delivery_errors.append(
                "strict delivery cannot pass without accepted artifact snapshots"
            )

    all_errors = list(errors) + claim_errors + delivery_errors
    if claim_errors or (claim is not None and any(
            e.startswith("revisions ") or "revisions task_id=" in e for e in claim_errors)):
        # Keep ledger_status distinct when only the claim/version layer fails.
        pass
    if all_errors:
        result["status"] = "INCOMPLETE"
    if claim_errors and not errors:
        result["ledger_status"] = "PASS" if not errors else result["ledger_status"]
        if any("revisions" in e for e in claim_errors) or any(
                e.startswith("unknown claim field") for e in claim_errors):
            result["status"] = "INCOMPLETE"
    if verify_delivery:
        result["delivery_status"] = "PASS" if not all_errors else "FAIL"
        if all_errors:
            result["status"] = "INCOMPLETE"
        else:
            result["status"] = "PASS"
            result["ledger_status"] = "PASS"
    elif not artifact_index:
        result["delivery_status"] = "UNVERIFIED"
    else:
        result["delivery_status"] = "BOUND" if not delivery_errors else "FAIL"

    result["errors"] = sorted(set(all_errors))
    result["result_event_ids"] = {
        tid: meta["result_event_id"] for tid, meta in artifact_index.items()
    }
    return result


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exit codes: 0 requested checks passed, 1 inconsistency or insufficient "
            "evidence, 2 bad arguments or malformed input.\n"
            "Default mode audits the ledger (and claim fields when provided). "
            "Strict mode (--verify-delivery --artifact-root DIR --claim FILE) also "
            "requires revisions and on-disk bytes matching the accepted snapshots."
        ),
    )
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--claim", type=Path)
    parser.add_argument("--verify-delivery", action="store_true",
                        help="Strict delivery verification against artifact-root")
    parser.add_argument("--artifact-root", type=Path,
                        help="Directory containing delivered ordinary files")
    args = parser.parse_args()
    if args.verify_delivery and (not args.claim or not args.artifact_root):
        parser.error("strict delivery requires --claim and --artifact-root")
    try:
        rows = [json.loads(line) for line in args.ledger.read_text(encoding="utf-8-sig").splitlines()
                if line.strip()]
        claim = json.loads(args.claim.read_text(encoding="utf-8-sig")) if args.claim else None
        if args.claim and not isinstance(claim, dict):
            raise ValueError("expected a report object")
        result = audit(
            rows,
            claim,
            verify_delivery=args.verify_delivery,
            artifact_root=args.artifact_root,
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(str(exc), file=__import__("sys").stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
