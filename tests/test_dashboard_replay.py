"""Dashboard sample replay + T24 convergence checks."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.replay import (  # noqa: E402
    DEFAULT_SAMPLE,
    build_dashboard,
    compute_state,
    load_jsonl,
    sanitize_events,
)
from rageswarm.scripts.state import ordered, replay  # noqa: E402


class DashboardReplayTests(unittest.TestCase):
    def test_sample_file_exists(self):
        self.assertTrue(DEFAULT_SAMPLE.is_file())

    def test_sample_mode_flags_disable_controls(self):
        payload = build_dashboard(sample=True)
        self.assertTrue(payload["sample"])
        self.assertEqual(payload["mode"], "sample")
        self.assertEqual(payload["badge"]["en"], "SAMPLE REPLAY")
        self.assertEqual(payload["badge"]["zh"], "样例回放")
        self.assertFalse(payload["controls"]["pause_enabled"])
        self.assertFalse(payload["controls"]["stop_enabled"])
        self.assertFalse(payload["controls"]["dispatch_enabled"])
        self.assertIn("Sample replay", payload["controls"]["reason"])

    def test_replay_converges_with_cli_stats(self):
        events = load_jsonl(DEFAULT_SAMPLE)
        state = compute_state(events)
        payload = build_dashboard(sample=True)
        self.assertEqual(payload["overview"]["passed"], state["passed"])
        self.assertEqual(payload["overview"]["total"], state["total"])
        self.assertEqual(payload["overview"]["reworks"], state["reworks"])
        self.assertEqual(payload["overview"]["first_rate"], state["first_rate"])
        self.assertEqual(payload["usage"]["total"], state["usage"]["total"])
        self.assertEqual(state["passed"], 1)
        self.assertEqual(state["total"], 1)
        self.assertEqual(state["reworks"], 1)
        self.assertEqual(state["usage"]["total"], 150)

    def test_duplicate_review_ignored(self):
        events = load_jsonl(DEFAULT_SAMPLE)
        state = replay(events)
        self.assertEqual(state["ignored"].get("evt-004b"), "duplicate review")
        self.assertEqual(state["reworks"], 1)

    def test_out_of_order_seq_sorted(self):
        events = load_jsonl(DEFAULT_SAMPLE)
        # File stores usage seq=10 before assign seq=1
        self.assertEqual(events[0]["event_id"], "evt-010")
        ordered_ids = [e["event_id"] for e in ordered(events)]
        self.assertEqual(ordered_ids[0], "evt-001")
        self.assertLess(ordered_ids.index("evt-001"), ordered_ids.index("evt-010"))

    def test_reconnect_full_replay_stable(self):
        events = load_jsonl(DEFAULT_SAMPLE)
        mid = len(events) // 2
        first = replay(events[:mid])
        full_a = replay(events)
        full_b = replay(events)  # reconnect: replay entire stream
        self.assertNotEqual(first["passed"], full_a["passed"])
        self.assertEqual(full_a["passed"], full_b["passed"])
        self.assertEqual(full_a["reworks"], full_b["reworks"])
        self.assertEqual(full_a["usage"]["total"], full_b["usage"]["total"])
        self.assertEqual(json.dumps(full_a["agents"], sort_keys=True),
                         json.dumps(full_b["agents"], sort_keys=True))

    def test_apology_recorded(self):
        state = compute_state(load_jsonl(DEFAULT_SAMPLE))
        self.assertIn("evt-007", state["apologies"])
        self.assertEqual(state["ignored"].get("evt-007"), "retracted")

    def test_event_text_escaped(self):
        payload = build_dashboard(sample=True)
        xss = next(e for e in payload["events"] if e["event_id"] == "evt-xss")
        self.assertIn("&lt;script&gt;", xss["body_en"])
        self.assertNotIn("<script>", xss["body_en"])
        safe = sanitize_events([{"body_en": "<b>x</b>", "kind": "feedback.generated"}])
        self.assertEqual(safe[0]["body_en"], "&lt;b&gt;x&lt;/b&gt;")


if __name__ == "__main__":
    unittest.main()
