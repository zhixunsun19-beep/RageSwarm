import json
from pathlib import Path
import unittest

from rageswarm.scripts.host import Host
from rageswarm.scripts.session import Session
from rageswarm.scripts.state import replay


def issue(worker, attributed=True):
    shared = dict(run_id="demo", task_id=worker, agent_instance_id=worker,
                  revision="v1", criterion_id="C1")
    return [dict(shared, event_id=worker+"-assign", kind="task.assigned"),
            dict(shared, event_id=worker+"-result", kind="worker.result"),
            dict(shared, event_id=worker+"-fail", kind="review.failed",
                 verified=True, attributed=attributed, evidence_refs=["checks/qa"],
                 defect_id="zeros", expected="01", observed="1")]


class ReviewIdentity(unittest.TestCase):
    def setUp(self):
        self.calls = []
        host = Host(tools={"assign": lambda _: "a", "follow_up": self.send})
        host.assign(dict(scope=[], role="QA"))
        self.session = Session(host)
        path = Path(__file__).parent / "fixtures/case_export_b.json"
        self.context = json.loads(path.read_text(encoding="utf8"))

    def send(self, who, body):
        self.calls.append((who, body))
        return "replied"

    def test_latest_unattributed_is_not_previous_worker(self):
        rows = issue("a") + issue("b", False)
        for cmd in ("SHOW ME PROOF", "WHO FUCKED UP"):
            self.assertEqual(self.session.control(cmd, rows, direct=True),
                             {"owner": "unknown", "refs": []})
            explicit = self.session.control(cmd, rows, direct=True, event_id="a-fail")
            self.assertEqual(explicit["owner"], "a")

    def test_obsolete_latest_does_not_redirect(self):
        rows = issue("a") + issue("b")
        rows.append(dict(rows[-2], event_id="b-next", revision="v2"))
        self.assertEqual(self.session.control("SHOW ME PROOF", rows, direct=True)["owner"], "unknown")

    def test_two_defects_one_evidence_and_retries(self):
        rows = issue("a")
        rows.append(dict(rows[-1], event_id="other", defect_id="order", observed="21"))
        for key in ("a-fail", "other", "a-fail", "other"):
            self.session.correct(rows, key, self.context)
        self.assertEqual(len(self.calls), 2)
        self.assertNotEqual(self.calls[0], self.calls[1])
        self.assertIn("21", self.calls[1][1])

    def test_duplicate_result_keeps_rework_dispatchable(self):
        rows = issue("a")
        before = replay(rows)
        rows.append(dict(rows[1], event_id="retry"))
        state = replay(rows)
        self.assertEqual(state["tasks"], before["tasks"])
        self.assertEqual(state["agents"], before["agents"])
        self.assertEqual(state["ignored"]["retry"], "duplicate result")
        self.session.correct(rows, "a-fail", self.context)
        self.assertEqual(len(self.calls), 1)

    def test_duplicate_result_cannot_clear_block(self):
        rows = issue("a")[:2]
        rows += [dict(rows[1], event_id="block", kind="task.blocked"),
                 dict(rows[1], event_id="retry")]
        self.assertEqual(replay(rows)["tasks"]["a"]["status"], "blocked")
        rows.append(dict(rows[1], event_id="next", revision="v2"))
        self.assertEqual(replay(rows)["tasks"]["a"]["status"], "review")
