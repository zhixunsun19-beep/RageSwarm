import json
from pathlib import Path
import unittest

from rageswarm.scripts.audit import audit
from rageswarm.scripts.engine import Engine, Options
from rageswarm.scripts.events import load_jsonl
from rageswarm.scripts.host import Host
from rageswarm.scripts.session import Session
from rageswarm.scripts.state import replay

FIX = Path(__file__).parent / "fixtures"


def event(kind, **fields):
    return dict(dict(kind=kind, run_id="r", event_id=kind, task_id="t",
                     agent_instance_id="w", criterion_id="C1", revision="v1",
                     verified=True, evidence_refs=["checks/test"]), **fields)


def run():
    return [event("run.started"), event("task.assigned", criteria=["C1"],
            criteria_text={"C1": "Keep zeros"}), event("worker.result")]


class AuditTests(unittest.TestCase):
    def test_sanitized_cursor_trace(self):
        result = audit(load_jsonl(FIX / "incomplete_run.jsonl"))
        self.assertEqual((result["passed"], result["total"]), (0, 14))
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("worker.result", result["ignored"]["evt-012"])
        self.assertIn("handoff.requested", result["ignored"]["evt-020"])
        self.assertEqual(result["pending_attribution"], ["evt-008"])
        self.assertEqual(result["scores"]["worker-clean-impl"], 80)

    def test_complete_and_claim(self):
        rows = run() + [event("review.passed"), event("worker.stopped", confirmed=True),
                        event("run.finished")]
        good = audit(rows)
        self.assertEqual(good["status"], "PASS")
        self.assertEqual(good["released"], ["w"])
        self.assertFalse(good["handed_off"])
        self.assertEqual(audit(rows, good)["status"], "PASS")
        self.assertIn("claim mismatch: passed", audit(rows, dict(good, passed=0))["errors"])
        self.assertEqual(audit(rows + [event("task.blocked")])["status"], "INCOMPLETE")

    def test_full_repair(self):
        rows = run() + [event("review.failed", attributed=True, requirement_clear=True),
                        event("worker.result", revision="v2", event_id="new"),
                        event("review.passed", revision="v2"), event("run.finished")]
        self.assertEqual(audit(rows)["status"], "PASS")
        self.assertEqual(audit(rows)["scores"]["w"], 70)

    def test_unresolved(self):
        for attribution, clear in [(True, False), (False, True), (True, None)]:
            rows = run() + [event("review.failed", attributed=attribution, requirement_clear=clear)]
            state = replay(rows)
            self.assertEqual(state["agents"]["w"]["score"], 80)
            self.assertEqual(state["tasks"]["t"]["status"], "rework")
            self.assertEqual(Session().control("WHO FUCKED UP", rows, direct=True)["owner"], "unknown")

    def test_invalid_pass(self):
        for update, why in [({"verified": False}, "verified=true"), ({"evidence_refs": []}, "evidence_refs"),
                            ({"criterion_id": "unknown"}, "criterion")]:
            result = audit(run() + [event("review.passed", **update)])
            self.assertIn(why, result["ignored"]["review.passed"])

    def test_cancel_is_not_finish(self):
        result = audit(run() + [event("run.cancelled"), event("worker.stopped"), event("run.finished")])
        self.assertTrue(result["stopped"])
        self.assertFalse(result["finished"])
        self.assertFalse(result["pending_stop"])

    def test_collect(self):
        rows = run()[:2]
        receipt = event("worker.result", revision="old")
        host = Host(tools={"assign": lambda _: "w", "collect": lambda _: receipt})
        host.assign(dict(scope=[], role="worker"))
        session = Session(host)
        args = dict(event_id="result", task_id="t", revision="v1", evidence_refs=["checks/test"])
        with self.assertRaises(ValueError):
            session.record_result(rows, **args)
        self.assertEqual(len(rows), 2)
        receipt["revision"] = "v1"
        session.record_result(rows, **args)
        self.assertEqual(replay(rows)["tasks"]["t"]["status"], "review")

    def test_recipe(self):
        engine = Engine(capture_recipes=True)
        case = json.loads((FIX / "case_export_b.json").read_text(encoding="utf8"))
        for revision in ("v1", "v2"):
            case["revision"] = revision
            msg = engine.prepare(case, Options(language="zh"), seed=11)
            recipe = engine.recipe(msg["message_id"])
            self.assertEqual(Engine.reproduce(recipe), msg)
            engine.submit(msg["message_id"], lambda *_: "replied")
        self.assertTrue(recipe["recent"])
        recipe["body_hash"] = "bad"
        with self.assertRaises(ValueError):
            Engine.reproduce(recipe)
        with self.assertRaisesRegex(ValueError, "proof"):
            Engine().prepare(dict(case, proof=["exit 0", "row count 97"]))

    def test_private(self):
        engine = Engine(capture_recipes=True)
        case = json.loads((FIX / "case_export_b.json").read_text(encoding="utf8"))
        msg = engine.prepare(case, Options(sensitive=True))
        with self.assertRaises(ValueError):
            engine.recipe(msg["message_id"])
