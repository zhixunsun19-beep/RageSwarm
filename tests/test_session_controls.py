import json
import unittest
from pathlib import Path
from rageswarm.scripts.session import Session
from rageswarm.scripts.host import Host, compare_bible, heckler
from rageswarm.scripts.engine import Engine, Options
from rageswarm.scripts.rage_language_engine.context_analyzer import group_clips

FIX = Path(__file__).parent / "fixtures"


class Controls(unittest.TestCase):
    def test_proof(self):
        rows = [json.loads(line) for line in (FIX / "handoff_stream.jsonl").read_text().splitlines()][:4]
        session = Session()
        for command in ("SHOW ME PROOF", "WHO FUCKED UP"):
            rows[-1]["attributed"] = False
            self.assertEqual(session.control(command, rows, direct=True)["owner"], "unknown")
            rows[-1]["attributed"] = True
            self.assertEqual(session.control(command, rows, direct=True),
                             {"owner": "w1", "refs": ["checks/1"]})
            self.assertIsNone(session.control(command, rows))

    def test_stop_command(self):
        host = Host(tools={"assign": lambda _: "w"})
        host.assign(dict(scope=[], role="QA"))
        session = Session(host)
        self.assertIsNone(session.control("STOP COOKING"))
        self.assertFalse(host.stopped)
        self.assertEqual(session.control("STOP COOKING", direct=True), {"w": "unknown"})
        self.assertTrue(host.stopped)

    def test_two_clips(self):
        self.assertEqual(group_clips([dict(source_id=s, event_id="same") for s in ("a", "b", "a")]),
                         [{"kind": "event", "id": "same", "sources": ["a", "b"]}])
        self.assertEqual(len(group_clips([dict(source_id=s) for s in "ab"])), 2)

    def test_stale_bible(self):
        self.assertEqual(compare_bible(FIX, {"case_export_b.json": "obsolete"}), ["case_export_b.json"])
        with self.assertRaises(ValueError):
            compare_bible(FIX, {"../private": "unknown"})

    def test_heckler(self):
        self.assertEqual(heckler(lambda: None, lambda: 1, 1), "insufficient")
        self.assertEqual(heckler(lambda: 0, lambda: 1, 1), "supported")

    def test_ten_and_replay(self):
        case = json.loads((FIX / "case_export_b.json").read_text(encoding="utf8"))
        engine = Engine()
        calls, previous = [], []

        def send(who, mid, body):
            calls.append(mid)
            return "replied"

        for i in range(10):
            row = dict(case, revision=f"v{i}", level=1)
            msg = engine.prepare(row, Options(rage="5"), seed=i)
            self.assertEqual(msg["level"], 5)
            mid = msg["message_id"]
            engine.submit(mid, send)
            engine.submit(engine.prepare(row)["message_id"], send)
            _, fp, _ = engine._meta[mid]
            if fp[0]:
                self.assertNotIn(fp[0], [a for a, b in previous[-3:]])
                self.assertNotIn(fp[1], [b for a, b in previous[-5:]])
                previous.append(fp)
        self.assertTrue(previous)
        self.assertEqual(len(calls), 10)
        self.assertEqual(len(set(calls)), 10)
