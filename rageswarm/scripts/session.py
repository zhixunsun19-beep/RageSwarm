"""Bind a verified review to one host dispatch. Keep one instance per run."""
from .state import replay
from .engine import Engine, Options
from .host import Host, proof


class Session:
    def __init__(self, host=None, *, capture_recipes=False):
        self.host=host or Host()
        self.engine=Engine(capture_recipes=capture_recipes)

    def control(self, command, events=(), *, direct=False, event_id=None):
        """Only the host can mark a direct user instruction in an active session."""
        if not direct:
            return None
        cmd = " ".join(command.upper().split())
        if cmd == "STOP COOKING":
            return self.host.stop()
        if cmd not in ("SHOW ME PROOF", "WHO FUCKED UP"):
            return None
        state = replay(events)
        for event in reversed(state["events"]):
            key = event["event_id"]
            if event_id is not None and key != event_id:
                continue
            # Select the latest failure before checking attribution. A missing
            # verdict must never redirect the query to an unrelated worker.
            if event["kind"] != "review.failed":
                continue
            if key not in state["corrections"] or key in state["pending_attribution"]:
                break
            task = state["tasks"][event["task_id"]]
            if (task["revision"] != event["revision"] or
                    task["agent"] != event["agent_instance_id"] or
                    event.get("attributed") is not True):
                break
            return proof(event)
        return {"owner": "unknown", "refs": []}

    def correct(self, events, event_id, context, options=Options(), *, pool=None, author='Boss'):
        state=replay(events)
        if state['paused'] or state['stopped'] or self.host.paused or self.host.stopped:
            raise RuntimeError('No new dispatch')
        if event_id not in state['corrections']:
            raise ValueError('No verified review')
        event=next(e for e in state['events'] if e['event_id']==event_id)
        task=state['tasks'][event['task_id']]
        criterion=event['criterion_id']
        issue=task['defects'].get(criterion,{}).get(event.get('defect_id') or criterion)
        if (not issue or issue['event_id']!=event_id or task['revision']!=event['revision']
                or task['agent']!=event['agent_instance_id'] or task['status']!='rework'):
            raise ValueError('Obsolete review')
        if issue['action']!='repair':
            raise RuntimeError(issue['action'])
        if event.get('attributed') is not True:
            raise ValueError('Investigate attribution first')
        case=dict(context,run=event['run_id'],worker=task['agent'],criterion=criterion,
                  revision=task['revision'],expected=event['expected'],observed=event['observed'],
                  verified=True,attributed=True,evidence=event['evidence_refs'][0],
                  level=issue['level'],task_id=event['task_id'],
                  defect_id=event.get('defect_id') or criterion)
        case['verified_history']=[
            dict(run=case['run'],worker=case['worker'],criterion=criterion,task=case['task'],
                 verified=True,evidence=e['evidence_refs'][0])
            for e in state['events'] if e['event_id'] in state['corrections']
            and e['event_id']!=event_id and e.get('attributed') is True
            and all(e.get(k)==event.get(k) for k in
                    ('agent_instance_id','task_id','criterion_id','defect_id'))]
        msg=self.engine.prepare(case,options,pool=pool)
        if not self.host.capabilities()['follow_up']:
            return msg
        if case['worker'] not in self.host.workers:
            raise ValueError('Unknown recipient')
        return self.engine.submit(msg['message_id'],lambda who,key,body:
            self.host.follow_up(who,key,body,author=author))

    def record_result(self, events, *, event_id, task_id, revision, evidence_refs,
                      artifacts=None):
        """Collect from the bound worker, then append only a matching structured receipt.

        Free-text replies require host verification and a separate manual result event.
        The caller owns persistence of the mutable, unsequenced ledger.
        When artifacts is provided it must be a relative-path -> sha256 map bound to
        this task, writer and revision.
        """
        state = replay(events)
        if not state["started"] or state["finished"] or state["stopped"] or self.host.stopped:
            raise RuntimeError("No running session")
        if any("seq" in e or e["event_id"] == event_id for e in events):
            raise ValueError("Use a fresh id and an unsequenced ledger")
        task = state["tasks"][task_id]
        who = task["agent"]
        event = dict(kind="worker.result", event_id=event_id, task_id=task_id,
                     agent_instance_id=who, revision=revision,
                     run_id=state["events"][0]["run_id"], evidence_refs=evidence_refs)
        if artifacts is not None:
            event["artifacts"] = artifacts
        if not isinstance(evidence_refs, list) or not evidence_refs or proof(event)["refs"] != evidence_refs:
            raise ValueError("Need valid evidence references")
        reason = replay([*events, event])["ignored"].get(event_id)
        if reason:
            raise ValueError(reason)
        receipt = self.host.collect(who)
        required = ("run_id", "task_id", "agent_instance_id", "revision", "evidence_refs")
        if not isinstance(receipt, dict) or any(receipt.get(k) != event[k] for k in required):
            raise ValueError("Collection receipt does not match the requested result")
        if artifacts is not None:
            if receipt.get("artifacts") != artifacts:
                raise ValueError("Collection receipt artifacts do not match the requested result")
        events.append(event)
        return event
