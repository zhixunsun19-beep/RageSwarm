"""Read-only event ledger audit. No host calls or external evidence execution."""
import argparse
import json
from pathlib import Path
from .events import normalize_stream
from .state import replay


def audit(events, claim=None):
    state = replay(normalize_stream(events))
    tasks = state["tasks"]
    missing = {tid: [c for c in t["criteria"] if c not in t["passed"]]
               for tid, t in tasks.items() if t["status"] != "passed"}
    errors = []
    if not state["started"]:
        errors.append("missing run.started")
    if not state["finished"]:
        errors.append("no accepted run.finished")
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
    result = {k: state[k] for k in ("passed", "total", "finished", "active", "released",
              "pending_stop", "pending_attribution", "ignored", "stopped", "handed_off")}
    result.update(missing=missing, tasks={k: t["status"] for k, t in tasks.items()},
                  scores={k: t["score"] for k, t in state["agents"].items()})
    result["status"] = "PASS" if not errors else "INCOMPLETE"
    if claim is not None:
        required = {"status", "passed", "total", "tasks"}
        if not isinstance(claim, dict) or not required.issubset(claim):
            errors.append("claim requires status, passed, total, tasks")
        else:
            for key in result.keys() & claim.keys():
                if json.dumps(result[key], sort_keys=True) != json.dumps(claim[key], sort_keys=True):
                    errors.append("claim mismatch: " + key)
    if errors:
        result["status"] = "INCOMPLETE"
    result["errors"] = sorted(errors)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--claim", type=Path)
    args = parser.parse_args()
    try:
        rows = [json.loads(line) for line in args.ledger.read_text(encoding="utf-8-sig").splitlines()
                if line.strip()]
        claim = json.loads(args.claim.read_text(encoding="utf-8-sig")) if args.claim else None
        if args.claim and not isinstance(claim, dict):
            raise ValueError("expected a report object")
        result = audit(rows, claim)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
