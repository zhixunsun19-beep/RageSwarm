import unittest
from pathlib import Path

from rageswarm.scripts.events import load_jsonl
from rageswarm.scripts import handoff
from rageswarm.scripts.state import replay

FIX = Path(__file__).parent / "fixtures"


def _assign(**extra):
    base = {
        "event_id": "a1",
        "kind": "task.assigned",
        "run_id": "demo",
        "task_id": "t1",
        "agent_instance_id": "w1",
        "revision": "v1",
        "files": ["src/a.py"],
        "criteria": ["C1"],
        "role": "Worker",
    }
    base.update(extra)
    return base


class StateTests(unittest.TestCase):
    def test_duplicate_review_scores_once(self):
        events = [
            _assign(),
            {"event_id": "r1", "kind": "worker.result", "run_id": "demo", "task_id": "t1",
             "agent_instance_id": "w1", "revision": "v1"},
            {"event_id": "f1", "kind": "review.failed", "run_id": "demo", "task_id": "t1",
             "agent_instance_id": "w1", "revision": "v1", "criterion_id": "C1", "defect_id": "D1",
             "attributed": True, "verified": True, "evidence_refs": ["checks/1"]},
            {"event_id": "f2", "kind": "review.failed", "run_id": "demo", "task_id": "t1",
             "agent_instance_id": "w1", "revision": "v1", "criterion_id": "C1", "defect_id": "D1",
             "attributed": True, "verified": True, "evidence_refs": ["checks/1"]},
        ]
        state = replay(events)
        self.assertEqual(state["agents"]["w1"]["score"], 70)
        self.assertEqual(state["ignored"]["f2"], "duplicate review")

    def test_mistaken_blame_reverts(self):
        events = [
            _assign(),
            {"event_id": "r1", "kind": "worker.result", "run_id": "demo", "task_id": "t1",
             "agent_instance_id": "w1", "revision": "v1"},
            {"event_id": "f1", "kind": "review.failed", "run_id": "demo", "task_id": "t1",
             "agent_instance_id": "w1", "revision": "v1", "criterion_id": "C1", "defect_id": "D1",
             "attributed": True, "verified": True, "evidence_refs": ["checks/1"]},
            {"event_id": "rv", "kind": "score.reverted", "run_id": "demo", "target": "f1",
             "evidence_refs": ["checks/recheck"]},
        ]
        state = replay(events)
        self.assertEqual(state["agents"]["w1"]["score"], 80)
        self.assertIn("f1", state["apologies"])

    def test_handoff_level5_new_instance_fresh_score(self):
        events = load_jsonl(FIX / "handoff_stream.jsonl")
        state = replay(events)
        defect = state["tasks"]["export"]["defects"]["C1"]["D1"]
        self.assertEqual(defect["level"], 5)
        self.assertEqual(defect["action"], "handoff_review")
        packet = handoff.packet(
            goal="preserve string IDs",
            revision="v4",
            files=["src/export.py"],
            completed=[],
            evidence=["checks/4"],
            tried=["cast to int", "regex strip"],
            hypothesis="parser coerces numeric-looking strings",
            remaining=["C1"],
        )
        events = events + [
            handoff.request_event("export", "w1", "v4", packet, run_id="demo", event_id="hr"),
            handoff.freeze_event("export", "w1", "v4", run_id="demo", event_id="hf"),
            handoff.accept_event("export", "w1", "w2", "v4", run_id="demo", event_id="ha"),
        ]
        state = replay(events)
        self.assertEqual(state["handed_off"], ["w1"])
        self.assertEqual(state["tasks"]["export"]["agent"], "w2")
        self.assertEqual(state["agents"]["w2"]["score"], 80)
        self.assertEqual(state["agents"]["w2"]["level"], 0)
        self.assertLess(state["agents"]["w1"]["score"], 80)
        summary = handoff.summary_for_successor(state, "export")
        self.assertEqual(summary["packet"]["tried"], ["cast to int", "regex strip"])


if __name__ == "__main__":
    unittest.main()
