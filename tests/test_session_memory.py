import unittest

from rageswarm.scripts.engine import Options
from rageswarm.scripts.host import Host
from rageswarm.scripts.memory import BlindReview, Spells
from rageswarm.scripts.session import Session


class SessionMemoryTests(unittest.TestCase):
    def test_session_prepare_without_transport(self):
        events = [
            {"event_id": "a1", "kind": "task.assigned", "run_id": "demo", "task_id": "t1",
             "agent_instance_id": "w1", "revision": "v1", "files": ["src/a.py"], "criteria": ["C1"]},
            {"event_id": "r1", "kind": "worker.result", "run_id": "demo", "task_id": "t1",
             "agent_instance_id": "w1", "revision": "v1"},
            {"event_id": "f1", "kind": "review.failed", "run_id": "demo", "task_id": "t1",
             "agent_instance_id": "w1", "revision": "v1", "criterion_id": "C1", "defect_id": "D1",
             "verified": True, "attributed": True, "evidence_refs": ["checks/1"],
             "expected": "ok", "observed": "bad"},
        ]
        context = {
            "domain": "programming",
            "role": ["worker", "员工"],
            "task": ["fix export", "修导出"],
            "next_action": ["Rerun C1", "重跑 C1"],
            "preserve": "scope",
            "proof": ["diff", "差异"],
        }
        msg = Session(Host()).correct(events, "f1", context, Options())
        self.assertEqual(msg["delivery"], "not_sent")
        self.assertEqual(msg["recipient"], "w1")

    def test_spells_require_owner_auth(self):
        spells = Spells()
        with self.assertRaises(PermissionError):
            spells.amend("r1", "save", {
                "trigger": "t", "scope": "s", "exceptions": "e", "basis": "b",
                "positive": "p", "negative": "n", "rule": "rule",
            }, authorized=False, source="owner")
        spells.amend("r1", "save", {
            "trigger": "mix counts", "scope": "comments", "exceptions": "none",
            "basis": "owner correction", "positive": "report both",
            "negative": "equate ratings to comments", "rule": "split metrics",
        }, authorized=True, source="owner")
        self.assertIn("r1", spells.view())

    def test_blind_review_hides_mapping_until_decide(self):
        review = BlindReview({"a": b"one", "b": b"two"}, "a", seed=0)
        self.assertTrue(set(review.samples).isdisjoint({"a", "b"}))
        labels = list(review.samples)
        ratings = {
            labels[0]: {"eligible": True, "reason": "complete", "correct": 1, "coverage": 1,
                        "regression_free": 1, "maintenance": 0.5},
            labels[1]: {"eligible": False, "reason": "fails gate", "correct": 0, "coverage": 0,
                        "regression_free": 0, "maintenance": 0},
        }
        decision = review.decide(ratings)
        self.assertEqual(decision["status"], "retest")
        self.assertIn(decision["winner"], ("a", "b"))


if __name__ == "__main__":
    unittest.main()
