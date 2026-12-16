"""Regression: a QA result must follow acceptance of the revision it checks."""
import tempfile
import unittest
from pathlib import Path

from rageswarm.scripts.audit import audit
from rageswarm.scripts.state import replay
from tests.test_delivery_pr3 import complete_v1, pass_all, result_event, write


class RecheckOrder(unittest.TestCase):
    def simulate(self, order):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        rows, claim, _, criteria = complete_v1(root)
        rows = [e for e in rows if e["kind"] not in ("worker.stopped", "run.finished")]
        rows.sort(key=lambda e: e.get("task_id", ""))
        for e in rows:
            if e["kind"] == "task.assigned" and e["task_id"] == "T-C":
                e["depends"] = ["T-A"]
        for k in "AC":
            rows.append(dict(kind="task.reopened", run_id="syn-pr3", event_id="open-"+k,
                             task_id="T-"+k, agent_instance_id="worker-"+k,
                             previous_revision="v1", clarification_id="fix-"+k,
                             reason="new schema", basis="DEF-1"))
        for k in order:
            tid, who, rid = "T-"+k, "worker-"+k, "v2-"+k
            path = "deliver/"+k+"/out.txt"
            art = {path: write(root/path, b"new schema")}
            rows.append(result_event(tid, who, "v2", rid, art, 1))
            rows.extend(pass_all(tid, who, "v2", criteria["ABC".index(k)], 2, rid)[0])
            claim["revisions"][tid] = "v2"
            claim["artifacts"][tid] = dict(revision="v2", artifacts=art, result_event_id=rid)
        rows.append(dict(kind="run.finished", run_id="syn-pr3", event_id="end"))
        for i, e in enumerate(rows, 1):
            e["seq"] = i
            e["occurred_at"] = e["recorded_at"] = f"2026-12-15T12:{i//60:02}:{i%60:02}+00:00"
        return replay(rows), audit(rows, claim, verify_delivery=True, artifact_root=root)

    def test_qa_before_upstream_rejected(self):
        state, report = self.simulate("CA")
        self.assertFalse(state["finished"])
        self.assertIn("T-C", state["pending_recheck"])
        self.assertIn("T-A", state["ignored"]["v2-C"])
        self.assertEqual(report["delivery_status"], "FAIL")

    def test_qa_after_upstream_accepted(self):
        state, report = self.simulate("AC")
        self.assertTrue(state["finished"])
        self.assertEqual(state["passed"], 24)
        self.assertEqual(report["delivery_status"], "PASS")
