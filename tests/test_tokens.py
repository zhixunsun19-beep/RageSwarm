import unittest
from pathlib import Path

from rageswarm.scripts.events import load_jsonl
from rageswarm.scripts.tokens import monitor

FIX = Path(__file__).parent / "fixtures"


class TokensTests(unittest.TestCase):
    def test_t10_dedupe_and_parent(self):
        events = load_jsonl(FIX / "usage_t10.jsonl")
        summary = monitor(events)
        self.assertEqual(summary["total"], 180)
        self.assertEqual(summary["known"], 180)
        parent = events + [{
            "event_id": "u-p",
            "kind": "usage.recorded",
            "run_id": "demo",
            "source": "fixture",
            "request_id": "P",
            "scope": "parent",
            "total": 180,
        }]
        with_parent = monitor(parent)
        self.assertEqual(with_parent["total"], 180)
        self.assertEqual(with_parent["known"], 180)

    def test_t11_partial_known(self):
        events = load_jsonl(FIX / "usage_t11.jsonl")
        summary = monitor(events, agents=("w1", "w2"))
        self.assertIsNone(summary["total"])
        self.assertEqual(summary["known"], 120)
        self.assertEqual(summary["agents"]["w1"]["total"], 120)
        self.assertIsNone(summary["agents"]["w2"]["total"])


if __name__ == "__main__":
    unittest.main()
