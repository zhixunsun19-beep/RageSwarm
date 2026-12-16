"""Pure replay of one trusted host event stream. No implicit sends."""
from copy import deepcopy
from pathlib import PurePosixPath
import json
import sys
from .tokens import monitor
from .host import proof
from .artifacts import snapshot_from_event

DEPARTMENTS = "Research Engineering Data Design Writing QA Audit HR".split()
HANDOFF = "goal revision files completed evidence tried hypothesis remaining".split()
APOLOGY = "My mistake. Finding and penalty withdrawn. 我判断错了，撤回结论和扣分。"


def ordered(events):
    records = {}
    runs = set()
    for e in deepcopy(list(events)):
        if "agent" in e:
            e.setdefault("agent_instance_id", e["agent"])
        if not isinstance(e.get("event_id"), str) or not e["event_id"] or not e.get("kind"):
            raise ValueError("Missing event_id or kind")
        runs.add(e.get("run_id", e.get("run")))
        prior = records.get(e["event_id"])
        if prior is not None and prior != e:
            raise ValueError(f"Conflicting event_id: {e['event_id']}")
        records[e["event_id"]] = e
    if len(runs - {None}) > 1:
        raise ValueError("Replay one run at a time")
    rows = list(records.values())
    has_seq = ["seq" in e for e in rows]
    if any(has_seq) and not all(has_seq):
        raise ValueError("Mixed seq presence: need integer seq on every event or none")
    if any(has_seq):
        if not all(type(e.get("seq")) is int for e in rows):
            raise ValueError("Need integer seq on every event or none")
        by_seq = {}
        for e in rows:
            other = by_seq.setdefault(e["seq"], e)
            if other["event_id"] != e["event_id"]:
                raise ValueError(f"Conflicting seq {e['seq']}: {other['event_id']} vs {e['event_id']}")
        rows.sort(key=lambda e: (e["seq"], e["event_id"]))
        expected = None
        for e in rows:
            if expected is not None and e["seq"] <= expected:
                raise ValueError(f"seq must be unique and strictly increasing within a run: {e['seq']}")
            expected = e["seq"]
    return rows


def paths(files):
    for item in files:
        p = PurePosixPath(item.replace("\\", "/").casefold())
        if not p.parts or p.is_absolute() or ".." in p.parts or ":" in str(p):
            raise ValueError("Require relative workspace scope")
        yield p


def conflict(files, tasks):
    taken = [p for t in tasks.values() if t["status"] not in ("passed", "frozen", "stopped")
             for p in paths(t["files"])]
    return any(a == b or a in b.parents or b in a.parents for a in paths(files) for b in taken)


def employee(role):
    return dict(role=role, score=80, level=0, status="assigned", passed=0,
                total=0, evidence_refs=[], promoted=False, streak=0)


def score(emp, delta):
    emp["score"] = min(100, max(0, emp["score"] + delta))


def failure(e, emp, prev):
    progress = bool(prev and e.get("fixed_assertions") and not e.get("regression"))
    stalled = prev["stalled"] + 1 if prev and not progress else 0
    level = max(1, prev["level"] - 1) if progress else min(4, 2 + stalled)
    delta = 0 if progress else (-15 if prev else -10)
    if e.get("minor") and not prev:
        level = 1
    if e.get("false_claim"):
        level, delta = 4, -25
    if e.get("fabricated") is True and e.get("reviewed") is True:
        level, delta = 5, -40
    if stalled >= 3 and e.get("reviewed") is True:
        level = 5
    score(emp, delta)
    emp["streak"] = 0
    return dict(level=level, stalled=stalled, event_id=e["event_id"], delta=delta,
                action="handoff_review" if level == 5 else
                "diagnose" if stalled >= 2 or level == 4 else "repair")


def replay(events):
    rows = ordered(events)
    rows_by_id = {e["event_id"]: e for e in rows}
    tasks, agents, meeting, ignored, apologies = {}, {}, {}, {}, {}
    first, passed, seen, active, handed = {}, set(), set(), set(), set()
    corrections, pending = [], set()
    paused = stopped = False
    reviewed = set()
    started = finished = False
    released, pending_attribution = set(), []
    frozen_rules = {}
    # Reversals are allowed only before the first close request.
    closed = False
    sealed = False
    submissions = {}
    clarification_ids = []
    revision_update_ids = []
    attributed_rework_ids = []
    penalty_ids = []
    parent_run_id = None
    for e in rows:
        if e["kind"] in ("run.finished", "run.cancelled"):
            closed = True
        if closed or e.get("score_kind") == "fixture_test":
            continue
        if e["kind"] in ("review.failed", "review.passed", "review.finding"):
            reviewed.add(e["event_id"])
        if e["kind"] == "score.reverted" and e.get("target") in reviewed and e.get("evidence_refs"):
            apologies[e["target"]] = APOLOGY

    def invalidate(task, emp, task_id):
        # Historical first-attempt metrics and rewards survive, current checks do not.
        for c in task["passed"]:
            passed.discard((task_id, c))
        emp["passed"] -= len(task["passed"])
        task["passed"].clear()
        emp.update(streak=0, promoted=False)

    def unresolved(dependencies):
        return [d for d in dependencies if d not in tasks
                or tasks[d]["status"] != "passed" or tasks[d].get("pending_recheck")]

    def mark_dependents_pending(task_id, dep_revision):
        # Transitive closure: direct and indirect dependents need re-QA.
        frontier = [task_id]
        seen = set()
        while frontier:
            current = frontier.pop()
            for other_id, other in tasks.items():
                if other_id in seen or current not in other.get("depends", []):
                    continue
                seen.add(other_id)
                frontier.append(other_id)
                other["pending_recheck"] = True
                other["recheck_of"] = task_id
                other["recheck_dep_revision"] = dep_revision
                # In-progress downstream work is stale against the reopened dependency.
                if other["status"] not in ("passed", "stopped", "frozen", "handoff"):
                    emp_other = agents.get(other["agent"])
                    if emp_other:
                        invalidate(other, emp_other, other_id)
                    if other["status"] in ("review", "rework"):
                        other["status"] = "working"
                        other["artifacts"] = None
                        other["result_event_id"] = None
                        for sub in list(submissions):
                            if sub[0] == other_id:
                                submissions.pop(sub, None)

    for e in rows:
        kind, key = e["kind"], e["event_id"]
        tid, name = e.get("task_id"), e.get("agent_instance_id")
        task = tasks.get(tid)
        revision = e.get("revision")
        refs = e.get("evidence_refs", [])
        criterion = e.get("criterion_id")
        if e.get("score_kind") == "fixture_test":
            ignored[key] = "fixture excluded"
            continue
        if finished:
            ignored[key] = "run already finished"
            continue
        if kind == "run.started":
            if e is not rows[0] or not e.get("run_id"):
                ignored[key] = "expected run.started first with run_id"
            else:
                started = True
                parent_run_id = e.get("parent_run_id")
            continue
        if kind == "run.finished":
            pending_recheck = [i for i, t in tasks.items() if t.get("pending_recheck")]
            if not started or stopped or paused or not tasks or active or pending or any(
                    t["status"] != "passed" for t in tasks.values()) or pending_recheck:
                ignored[key] = (
                    "cannot finish: pending recheck " + ", ".join(pending_recheck)
                    if pending_recheck else
                    "cannot finish: check start, workers and outstanding criteria"
                )
            else:
                finished = True
                sealed = True
            continue
        if kind == "score.reverted" and e.get("target") not in apologies:
            ignored[key] = "invalid or late reversal"
            continue
        if key in apologies:
            ignored[key] = "retracted"
            if kind == "review.finding":
                seen.add((name, tid, criterion, revision, "finding"))
            else:
                seen.add((name, tid, criterion, revision, e.get("defect_id") or criterion, kind))
            continue
        if kind == "run.cancelled":
            paused = stopped = True
            sealed = True
            pending.update(active)
            continue
        # Cancellation seals new work, but still accepts pending stop acknowledgements.
        if kind == "worker.stopped" and name in pending:
            pending.remove(name)
            active.discard(name)
            agents[name]["status"] = "stopped"
            for item in tasks.values():
                if item["agent"] == name and item["status"] != "passed":
                    item["status"] = "stopped"
            continue
        if kind.startswith("usage.") or kind.startswith("score."):
            continue
        if kind.startswith("feedback."):
            # Clarification follow-ups are counted by unique business id, not message volume.
            clar_id = e.get("clarification_id") or e.get("defect_id")
            if e.get("clarification") is True or e.get("followup_kind") == "clarification":
                if isinstance(clar_id, str) and clar_id.strip() and clar_id not in clarification_ids:
                    clarification_ids.append(clar_id)
            continue
        if stopped:
            ignored[key] = "cancelled"
            continue
        if kind == "board.meeting":
            paused = True
            meeting = {n: "unknown" for n in sorted(active)}
            continue
        if kind == "board.reply" and paused and name in meeting:
            meeting[name] = e.get("report") or "unknown"
            continue
        if kind == "board.resume":
            if e.get("checked") is True and e.get("checkpoints") == {
                i: [t["agent"], t["revision"]] for i, t in tasks.items()
            }:
                paused = False
            else:
                ignored[key] = "verify writers and versions"
            continue
        if kind == "task.assigned":
            criteria = list(dict.fromkeys(e.get("criteria") or [criterion or "C1"]))
            files = e.get("files", [])
            depends = list(e.get("depends", []))
            if (paused or task or not tid or not name or name in active or name in handed or name in released
                    or conflict(files, tasks) or
                    unresolved(depends)):
                ignored[key] = "assignment blocked"
                continue
            rules = e.get("criteria_text", {})
            frozen_rules[tid] = rules if isinstance(rules, dict) else {}
            tasks[tid] = dict(agent=name, status="assigned", revision=revision, files=files,
                              criteria=criteria, defects={}, history=[], passed=[],
                              depends=depends, artifacts=None, result_event_id=None,
                              pending_recheck=False, first_passed_score=None)
            emp = agents.setdefault(name, employee(e.get("role", "Worker")))
            emp.update(status="assigned", total=emp["total"] + len(criteria))
            active.add(name)
            continue
        if kind == "task.reopened":
            if (paused or not task or task["status"] != "passed" or not tid or not name
                    or task["agent"] != name):
                ignored[key] = "reopen blocked: need passed task and current owner"
                continue
            if name in active:
                ignored[key] = "reopen blocked: worker already active"
                continue
            if conflict(task["files"], {i: t for i, t in tasks.items() if i != tid}):
                ignored[key] = "reopen blocked: write scope conflict"
                continue
            prev = e.get("previous_revision")
            if prev != task["revision"]:
                ignored[key] = "reopen previous_revision mismatch"
                continue
            clar_id = e.get("clarification_id")
            basis = e.get("basis")
            reason = e.get("reason")
            if not (isinstance(clar_id, str) and clar_id.strip() and isinstance(basis, str)
                    and basis.strip() and isinstance(reason, str) and reason.strip()):
                ignored[key] = "reopen needs clarification_id, reason and basis"
                continue
            if name in released or name in handed or agents.get(name, {}).get("status") == "stopped":
                if e.get("reactivate") is not True:
                    ignored[key] = "released or stopped worker needs reactivate=true"
                    continue
                released.discard(name)
                handed.discard(name)
            emp = agents[name]
            invalidate(task, emp, tid)
            if isinstance(e.get("criteria_text"), dict) and e["criteria_text"]:
                frozen_rules[tid] = e["criteria_text"]
            task.setdefault("old_versions", []).append(task["revision"])
            task.update(status="assigned", defects={}, artifacts=None, result_event_id=None,
                        reopen_of=prev, clarification_id=clar_id)
            # Drop accepted submissions for this task so a new result is required.
            for sub in list(submissions):
                if sub[0] == tid:
                    submissions.pop(sub, None)
            # Reopen only increments clarification follow-ups. Version updates wait for
            # an accepted new-revision worker.result (task + revision + event id).
            mark_dependents_pending(tid, prev)
            active.add(name)
            emp["status"] = "assigned"
            if clar_id not in clarification_ids:
                clarification_ids.append(clar_id)
            continue
        if kind == "worker.stopped":
            if (task and task["agent"] == name and task["status"] == "passed"
                    and revision == task["revision"] and e.get("confirmed") is True
                    and name not in active):
                released.add(name)
            else:
                ignored[key] = "stop needs cancellation or confirmed completed task"
            continue
        if kind == "review.finding" and name in agents and refs and e.get("verified") is True:
            ident = (name, tid, criterion, revision, "finding")
            if ident not in seen:
                score(agents[name], 5)
                seen.add(ident)
            continue
        # Same-revision resubmissions are diagnosed even after pass: identical
        # artifacts stay idempotent, divergent hashes conflict.
        if kind == "worker.result" and task and task["agent"] == name and isinstance(revision, str):
            submission = (tid, name, revision)
            if submission in submissions:
                try:
                    artifact_snap = snapshot_from_event(e) if "artifacts" in e else None
                except ValueError as exc:
                    ignored[key] = f"invalid artifacts: {exc}"
                    continue
                prior_event = rows_by_id[submissions[submission]]
                prior_snap = snapshot_from_event(prior_event) if "artifacts" in prior_event else None
                if artifact_snap == prior_snap:
                    ignored[key] = "duplicate result"
                else:
                    ignored[key] = "result artifact conflict for same revision"
                continue
        if (not task or task["agent"] != name or task["status"] == "passed"
                or task["status"] == "frozen" and kind != "handoff.accepted"):
            ignored[key] = "not current writer"
            continue
        emp = agents[name]
        if kind == "handoff.accepted":
            new = e.get("successor")
            if (paused or task["status"] != "frozen" or not new or new in agents
                    or conflict(task["files"], tasks) or revision != task["revision"]):
                ignored[key] = "not safe to reassign"
                continue
            task["history"].append(dict(agent=name, packet=task["packet"], defects=task["defects"]))
            invalidate(task, emp, tid)
            task.update(agent=new, defects={}, status="assigned")
            agents[new] = employee(e.get("role", emp["role"]))
            agents[new]["total"] = len(task["criteria"]) - len(task["passed"])
            active.add(new)
            continue
        if kind == "handoff.frozen" and task["status"] != "handoff":
            ignored[key] = "missing handoff.requested"
            continue
        if kind == "handoff.frozen" and task["status"] == "handoff" and e.get("confirmed") is True and revision == task["revision"]:
            task["status"] = emp["status"] = "frozen"
            active.discard(name)
            handed.add(name)
            emp["level"] = 0
            continue
        if task["status"] == "handoff":
            ignored[key] = "writing suspended"
            continue
        # Reopening allows preparation, not acceptance against an old upstream.
        if kind in ("worker.result", "review.passed", "review.failed"):
            waiting = unresolved(task.get("depends", []))
            if waiting:
                ignored[key] = "pending dependencies: " + ", ".join(map(str, waiting))
                continue
        if kind == "worker.result":
            if not isinstance(revision, str) or not revision.strip() or revision in task.setdefault("old_versions", []):
                ignored[key] = "stale revision"
                continue
            try:
                artifact_snap = snapshot_from_event(e) if "artifacts" in e else None
            except ValueError as exc:
                ignored[key] = f"invalid artifacts: {exc}"
                continue
            submission = (tid, name, revision)
            prior = submissions.get(submission)
            if prior is not None:
                prior_event = rows_by_id[prior]
                prior_snap = snapshot_from_event(prior_event) if "artifacts" in prior_event else None
                if artifact_snap == prior_snap:
                    ignored[key] = "duplicate result"
                    continue
                ignored[key] = "result artifact conflict for same revision"
                continue
            submissions[submission] = key
            if revision != task["revision"]:
                invalidate(task, emp, tid)
                task["old_versions"].append(task["revision"])
                # Count after accepting a new revision post-reopen; dedupe by task/version/event.
                if task.get("clarification_id"):
                    update_key = f"{tid}:{revision}:{key}"
                    if update_key not in revision_update_ids:
                        revision_update_ids.append(update_key)
            task.update(status="review", revision=revision, artifacts=artifact_snap,
                        result_event_id=key)
        elif kind == "task.blocked":
            task.update(status="blocked", reason=e.get("reason"))
        elif kind == "worker.started" and not paused:
            task.update(status="working")
        elif revision != task["revision"] or not revision:
            ignored[key] = ("missing worker.result for revision " + str(revision)
                            if kind.startswith("review.") and (tid, name, revision) not in submissions
                            else "revision mismatch")
            continue
        elif kind == "handoff.requested":
            packet = e.get("packet", {})
            if (e.get("reviewed") is not True or not all(k in packet for k in HANDOFF)
                    or packet["revision"] != revision or packet["files"] != task["files"]):
                ignored[key] = "need review and current packet"
                continue
            task.update(status="handoff", packet=packet)
        elif kind in ("review.failed", "review.passed"):
            if (tid, name, revision) not in submissions:
                ignored[key] = "missing worker.result for revision " + str(revision)
                continue
            if task["status"] not in ("review", "rework"):
                ignored[key] = "task not reviewable"
                continue
            if e.get("verified") is not True:
                ignored[key] = "verified=true required"
                continue
            if not isinstance(refs, list) or not refs or proof(e)["refs"] != refs:
                ignored[key] = "invalid evidence_refs"
                continue
            if criterion not in task["criteria"]:
                ignored[key] = "unknown criterion"
                continue
            # Acceptance events may cite the accepted result; content checks stay outside replay.
            if e.get("result_event_id") and e.get("result_event_id") != task.get("result_event_id"):
                ignored[key] = "result_event_id mismatch"
                continue
            check = (tid, criterion)
            defect = e.get("defect_id") or criterion
            ident = (name, tid, criterion, revision, defect, kind)
            if ident in seen:
                ignored[key] = "duplicate review"
                continue
            seen.add(ident)
            emp["evidence_refs"] = refs
            initial = check not in first
            first.setdefault(check, kind == "review.passed")
            if kind == "review.failed":
                if criterion in task["passed"]:
                    task["passed"].remove(criterion)
                    passed.discard(check)
                    emp["passed"] = max(0, emp["passed"] - 1)
                issues = task["defects"].setdefault(criterion, {})
                rule = frozen_rules[tid].get(criterion)
                clear = isinstance(rule, str) and bool(rule.strip())
                if (e.get("attributed") is not True or e.get("requirement_clear") is False
                        or (started and (not clear or e.get("requirement_clear") is not True))):
                    pending_attribution.append(key)
                    issues[defect] = dict(action="investigate", level=0, delta=0,
                                          stalled=0, event_id=key)
                else:
                    previous = issues.get(defect)
                    if previous and previous["action"] == "investigate":
                        previous = None
                    before = emp["score"]
                    issues[defect] = failure(e, emp, previous)
                    if emp["score"] < before and key not in penalty_ids:
                        penalty_ids.append(key)
                    if key not in attributed_rework_ids:
                        attributed_rework_ids.append(key)
                task["status"] = "rework"
                corrections.append(key)
            elif check not in passed:
                # A contradictory verdict requires a new submission or score reversal.
                if any(rows_by_id[d["event_id"]]["revision"] == revision
                       for d in task["defects"].get(criterion, {}).values()):
                    ignored[key] = "failed revision requires resubmission"
                    continue
                task["defects"].pop(criterion, None)
                passed.add(check)
                task["passed"].append(criterion)
                emp["passed"] += 1
                emp["streak"] += 1
                # Do not repeat first-pass rewards for criteria already rewarded once.
                if initial:
                    score(emp, 10)
                if len(task["passed"]) == len(task["criteria"]):
                    task["status"] = "passed"
                    deps_ok = all(
                        (dep := tasks.get(d)) is not None
                        and dep["status"] == "passed"
                        and not dep.get("pending_recheck")
                        for d in task.get("depends", [])
                    )
                    # Clear only when dependencies are currently valid at accepted revisions.
                    if deps_ok:
                        task["pending_recheck"] = False
                        task["recheck_of"] = None
                        task["recheck_dep_revision"] = None
                    active.discard(name)
            emp["level"] = max((d["level"] for group in task["defects"].values()
                                for d in group.values()), default=0)
            emp["promoted"] = emp["streak"] >= 2 and not emp["level"]
        emp["status"] = task["status"]

    done = [k for k, t in tasks.items()
            if t["status"] == "passed" and not t.get("pending_recheck")]
    pending_recheck_ids = sorted(k for k, t in tasks.items() if t.get("pending_recheck"))
    # Pending-recheck tasks keep historical passes but do not count as current effective passes.
    effective_passed = sum(
        1 for tid, _criterion in passed
        if not tasks.get(tid, {}).get("pending_recheck")
    )
    roster = {k: [t["agent"], *(item["agent"] for item in t["history"])] for k, t in tasks.items()}
    usage = monitor([e for e in rows if e["kind"] == "usage.recorded"], agents, done, handed, roster)
    # reworks keeps the historical ticket count. New counters are unique business ids.
    return dict(started=started, finished=finished, sealed=sealed, released=sorted(released),
                pending_attribution=pending_attribution, agents=agents, tasks=tasks, departments=DEPARTMENTS, meeting=meeting,
                paused=paused, stopped=stopped, pending_stop=sorted(pending),
                active=sorted(active), handed_off=sorted(handed),
                events=rows, ignored=ignored, apologies=apologies, corrections=corrections,
                passed=effective_passed, total=sum(len(t["criteria"]) for t in tasks.values()),
                pending_recheck=pending_recheck_ids,
                first_rate=sum(first.values()) / len(first) if first else None,
                reworks=len(corrections),
                clarification_followups=len(clarification_ids),
                revision_updates=len(revision_update_ids),
                attributed_reworks=len(attributed_rework_ids),
                penalties=len(penalty_ids),
                clarification_ids=list(clarification_ids),
                revision_update_ids=list(revision_update_ids),
                attributed_rework_ids=list(attributed_rework_ids),
                penalty_ids=list(penalty_ids),
                parent_run_id=parent_run_id,
                level=max((a["level"] for a in agents.values()), default=0),
                usage=usage)


def reduce(state, event):
    return replay([*state.get("events", []), event])


if __name__ == "__main__":
    print(json.dumps(replay([json.loads(line) for line in sys.stdin if line.strip()])))

