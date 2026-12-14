import json
import unittest
from pathlib import Path

from rageswarm.scripts.engine import Engine, Options, candidates, choose, pair, parse
from rageswarm.scripts.rage_language_engine import (
    FingerprintMemory,
    analyze,
    compose_prompt,
    curve,
    screen_candidate,
)

FIX = Path(__file__).parent / "fixtures"


def load_case(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


class EngineTests(unittest.TestCase):
    def test_five_candidates(self):
        case = load_case("case_export_b.json")
        pool = candidates(case, seed=7)
        self.assertEqual(len(pool), 5)
        self.assertTrue(all(c["approved"] is True and c["accuracy"] == 3 for c in pool))
        self.assertTrue(any("id column" in c["joke"][0].lower() for c in pool))
        tailored = candidates({k: v for k, v in case.items() if k != "object"}, seed=7)
        self.assertIn("leading", tailored[0]["joke"][0].lower())

    def test_reject_inaccurate_pool(self):
        case = load_case("case_export_b.json")
        pool = candidates(case, seed=1)
        pool[0]["accuracy"] = 2
        pool[0]["approved"] = True
        score, *_ = choose(pool, [], set())
        # best remaining still ok, but inaccurate row never ranks via accuracy filter
        self.assertGreater(score, 0)
        bad_only = [dict(pool[0], accuracy=2, relevance=3, readability=2)]
        score2, opening, *_ = choose(bad_only, [], set())
        self.assertEqual(score2, 0)
        self.assertEqual(opening, ("", ""))

    def test_repetition_filter_blocks_recent(self):
        mem = FingerprintMemory(20)
        self.assertTrue(mem.accept("Hold up!", "Did the ID column retire?"))
        gate = mem.conflicts("Hold up!", "Did the ID column retire?")
        self.assertTrue(gate["blocked"])
        self.assertTrue(gate["opening_recent3"])
        self.assertTrue(gate["joke_recent5"])

    def test_bilingual_number_and_negation(self):
        en, zh = pair(("no leading zeros in v1.2", "v1.2 中没有前导零"))
        self.assertIn("v1.2", en)
        self.assertIn("v1.2", zh)
        with self.assertRaises(ValueError):
            pair(("no leading zeros", "有前导零"))
        with self.assertRaises(ValueError):
            pair(("expected 4%", "预期 5%"))

    def test_compose_fixtures_a_and_b(self):
        eng = Engine()
        for name in ("case_research_a.json", "case_export_b.json"):
            case = load_case(name)
            msg = eng.prepare(case, Options(), seed=3)
            self.assertEqual(msg["delivery"], "not_sent")
            self.assertIn(case["criterion"], msg["body_en"])
            self.assertIn(case["criterion"], msg["body_zh"])
            self.assertTrue(msg["display"])

    def test_silent_hides_display(self):
        case = load_case("case_export_b.json")
        opt = parse("$rageswarm --silent fix")
        msg = Engine().prepare(case, opt, seed=1)
        self.assertEqual(msg["display"], "")
        self.assertEqual(msg["level"], 0)

    def test_context_and_prompt_helpers(self):
        ctx = json.loads((FIX / "context-tests.json").read_text(encoding="utf-8"))
        ready = analyze(ctx["ready_case"])
        self.assertTrue(ready["ready"])
        incomplete = analyze(ctx["incomplete_case"])
        self.assertFalse(incomplete["ready"])
        prompt = compose_prompt(ctx["ready_case"])
        self.assertEqual(prompt["candidate_count"], 5)
        self.assertFalse(prompt["config"]["exaggerate_facts"])
        self.assertEqual(curve(2), ("anomaly", "sarcasm", "action"))
        screened = screen_candidate(
            "Did the ID invent a 99% speedup?",
            facts={"expected": '["01"]', "observed": "[1]"},
        )
        self.assertFalse(screened["approved"])


if __name__ == "__main__":
    unittest.main()
