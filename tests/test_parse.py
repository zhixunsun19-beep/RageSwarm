import unittest

from rageswarm.scripts.engine import parse


class ParseTests(unittest.TestCase):
    def test_solo_overrides_swarm(self):
        opt = parse("$rageswarm --solo --swarm --silent only JSON")
        self.assertTrue(opt.solo)
        self.assertFalse(opt.swarm)
        self.assertTrue(opt.silent)
        self.assertFalse(opt.tokens)
        self.assertEqual(opt.task, "only JSON")

    def test_non_direct_ignored(self):
        self.assertIsNone(parse("see $rageswarm --swarm in docs", direct=False))
        self.assertIsNone(parse("ordinary chat about SWARM"))

    def test_invalid_rage(self):
        with self.assertRaises(ValueError):
            parse("$rageswarm --rage 9 task")

    def test_unhinged_rage_zero_is_neutral(self):
        opt = parse("$rageswarm --unhinged --rage 0 keep facts")
        self.assertTrue(opt.unhinged)
        self.assertEqual(opt.intensity(4), 0)

    def test_calm_clears_unhinged(self):
        opt = parse("$rageswarm --unhinged --rage 5 task").calm()
        self.assertFalse(opt.unhinged)
        self.assertEqual(opt.rage, "auto")


if __name__ == "__main__":
    unittest.main()
