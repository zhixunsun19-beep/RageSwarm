import unittest

from rageswarm.scripts.host import Host, proof


class HostTests(unittest.TestCase):
    def test_solo_without_assign_capability(self):
        host = Host()
        result = host.assign({"scope": ["src/a.py"], "role": "Worker"})
        self.assertEqual(result, {"mode": "solo", "delivery": "not_sent"})
        self.assertFalse(host.capabilities()["assign"])

    def test_reward_fiction_marker(self):
        host = Host()
        text = host.reward("morse", negative=True)
        self.assertTrue(text.startswith("[模拟剧情 / fiction]"))
        self.assertIn("HELP ME", text)
        self.assertEqual(host.reward("Claudia"), "")  # one bit per task

    def test_reward_disabled_when_silent(self):
        host = Host()
        self.assertEqual(host.reward("leave", silent=True), "")

    def test_proof_unknown_without_verified_refs(self):
        self.assertEqual(proof({"evidence_refs": ["../secret"], "verified": True})["owner"], "unknown")
        row = proof({
            "evidence_refs": ["checks/ok"],
            "verified": True,
            "agent_instance_id": "w1",
        })
        self.assertEqual(row["owner"], "w1")


if __name__ == "__main__":
    unittest.main()
