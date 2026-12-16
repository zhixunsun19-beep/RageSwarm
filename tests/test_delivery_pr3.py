"""RS-010..RS-015 synthetic fixtures for RageSwarm PR3 delivery verification."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from rageswarm.scripts.artifacts import normalize_relpath, sha256_file, validate_manifest
from rageswarm.scripts.audit import audit
from rageswarm.scripts.share import pack_share, redact_tree, scan_tree, scan_zip
from rageswarm.scripts.state import ordered, replay

ROOT = Path(__file__).resolve().parents[1]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write(path: Path, data: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return digest(data)


def base_events(criteria_a=None, criteria_b=None, criteria_c=None):
    criteria_a = criteria_a or [f"A{i:02d}" for i in range(1, 9)]
    criteria_b = criteria_b or [f"B{i:02d}" for i in range(1, 9)]
    criteria_c = criteria_c or [f"C{i:02d}" for i in range(1, 9)]
    text_a = {c: f"rule {c}" for c in criteria_a}
    text_b = {c: f"rule {c}" for c in criteria_b}
    text_c = {c: f"rule {c}" for c in criteria_c}
    rows = [
        {"kind": "run.started", "run_id": "syn-pr3", "event_id": "e0",
         "occurred_at": "2026-12-15T12:00:00+00:00", "recorded_at": "2026-12-15T12:00:01+00:00", "seq": 1},
        {"kind": "task.assigned", "run_id": "syn-pr3", "event_id": "eA", "task_id": "T-A",
         "agent_instance_id": "worker-A", "revision": "v1", "criteria": criteria_a,
         "criteria_text": text_a, "files": ["deliver/A/"], "seq": 2,
         "occurred_at": "2026-12-15T12:00:02+00:00", "recorded_at": "2026-12-15T12:00:02+00:00"},
        {"kind": "task.assigned", "run_id": "syn-pr3", "event_id": "eB", "task_id": "T-B",
         "agent_instance_id": "worker-B", "revision": "v1", "criteria": criteria_b,
         "criteria_text": text_b, "files": ["deliver/B/"], "seq": 3,
         "occurred_at": "2026-12-15T12:00:02+00:00", "recorded_at": "2026-12-15T12:00:03+00:00"},
        {"kind": "task.assigned", "run_id": "syn-pr3", "event_id": "eC", "task_id": "T-C",
         "agent_instance_id": "worker-C", "revision": "v1", "criteria": criteria_c,
         "criteria_text": text_c, "files": ["deliver/C/"], "depends": [], "seq": 4,
         "occurred_at": "2026-12-15T12:00:02+00:00", "recorded_at": "2026-12-15T12:00:04+00:00"},
    ]
    return rows, criteria_a, criteria_b, criteria_c


def result_event(tid, worker, revision, event_id, artifacts, seq):
    return {
        "kind": "worker.result", "run_id": "syn-pr3", "event_id": event_id,
        "task_id": tid, "agent_instance_id": worker, "revision": revision,
        "evidence_refs": [f"evidence/{tid.lower()}-{revision}"],
        "artifacts": artifacts, "seq": seq,
        "occurred_at": "2026-12-15T12:01:00+00:00",
        "recorded_at": "2026-12-15T12:01:01+00:00",
    }


def pass_all(tid, worker, revision, criteria, start_seq, result_event_id):
    rows = []
    seq = start_seq
    for c in criteria:
        rows.append({
            "kind": "review.passed", "run_id": "syn-pr3", "event_id": f"pass-{tid}-{c}-{revision}",
            "task_id": tid, "agent_instance_id": worker, "revision": revision,
            "criterion_id": c, "verified": True,
            "evidence_refs": [f"checks/{tid.lower()}-{c}"],
            "result_event_id": result_event_id, "seq": seq,
            "occurred_at": "2026-12-15T12:02:00+00:00",
            "recorded_at": "2026-12-15T12:02:01+00:00",
        })
        seq += 1
    return rows, seq


def complete_v1(tmpdir: Path):
    rows, ca, cb, cc = base_events()
    ha = write(tmpdir / "deliver" / "A" / "out.txt", b"A-v1\n")
    hb = write(tmpdir / "deliver" / "B" / "out.txt", b"B-v1\n")
    hc = write(tmpdir / "deliver" / "C" / "out.txt", b"C-v1\n")
    art_a = {"deliver/A/out.txt": ha}
    art_b = {"deliver/B/out.txt": hb}
    art_c = {"deliver/C/out.txt": hc}
    rows += [
        result_event("T-A", "worker-A", "v1", "res-A-v1", art_a, 5),
        result_event("T-B", "worker-B", "v1", "res-B-v1", art_b, 6),
        result_event("T-C", "worker-C", "v1", "res-C-v1", art_c, 7),
    ]
    seq = 8
    more, seq = pass_all("T-A", "worker-A", "v1", ca, seq, "res-A-v1")
    rows += more
    more, seq = pass_all("T-B", "worker-B", "v1", cb, seq, "res-B-v1")
    rows += more
    more, seq = pass_all("T-C", "worker-C", "v1", cc, seq, "res-C-v1")
    rows += more
    for worker, tid, rev in (("worker-A", "T-A", "v1"), ("worker-B", "T-B", "v1"), ("worker-C", "T-C", "v1")):
        rows.append({
            "kind": "worker.stopped", "run_id": "syn-pr3", "event_id": f"stop-{tid}",
            "task_id": tid, "agent_instance_id": worker, "revision": rev,
            "confirmed": True, "seq": seq,
        })
        seq += 1
    rows.append({"kind": "run.finished", "run_id": "syn-pr3", "event_id": "fin", "seq": seq})
    claim = {
        "status": "PASS", "passed": 24, "total": 24,
        "tasks": {"T-A": "passed", "T-B": "passed", "T-C": "passed"},
        "revisions": {"T-A": "v1", "T-B": "v1", "T-C": "v1"},
        "artifacts": {
            "T-A": {"revision": "v1", "result_event_id": "res-A-v1", "artifacts": art_a},
            "T-B": {"revision": "v1", "result_event_id": "res-B-v1", "artifacts": art_b},
            "T-C": {"revision": "v1", "result_event_id": "res-C-v1", "artifacts": art_c},
        },
    }
    return rows, claim, {"T-A": art_a, "T-B": art_b, "T-C": art_c}, (ca, cb, cc)


class DeliveryPR3Tests(unittest.TestCase):
    def test_r02_revision_claim_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows, claim, _, _ = complete_v1(Path(tmp))
            good = audit(rows, claim)
            self.assertEqual(good["status"], "PASS")
            wrong = dict(claim, revisions={"T-A": "intentionally-wrong", "T-B": "v1", "T-C": "v1"})
            bad = audit(rows, wrong)
            self.assertEqual(bad["status"], "INCOMPLETE")
            self.assertTrue(any("revisions task_id=T-A" in e for e in bad["errors"]))
            missing = dict(claim, revisions={"T-A": "v1", "T-B": "v1"})
            self.assertTrue(any("missing tasks" in e for e in audit(rows, missing)["errors"]))
            extra = dict(claim, revisions={**claim["revisions"], "T-D": "v1"})
            self.assertTrue(any("unknown tasks" in e for e in audit(rows, extra)["errors"]))
            empty = dict(claim, revisions={**claim["revisions"], "T-A": ""})
            self.assertTrue(any("non-empty string" in e for e in audit(rows, empty)["errors"]))
            badtype = dict(claim, revisions={**claim["revisions"], "T-A": 1})
            self.assertTrue(any("non-empty string" in e for e in audit(rows, badtype)["errors"]))
            typo = dict(claim)
            typo.pop("revisions")
            typo["revisons"] = claim["revisions"]
            self.assertTrue(any("revisons" in e for e in audit(rows, typo)["errors"]))

    def test_r03_old_ledger_unverified_delivery(self):
        # In-repo synthetic legacy ledger: accepted results without artifact bindings.
        criteria = [f"L{i}" for i in range(1, 4)]
        text = {c: f"rule {c}" for c in criteria}
        rows = [
            {"kind": "run.started", "run_id": "legacy-syn", "event_id": "L0",
             "timestamp": "2026-12-15T11:00:00Z"},
            {"kind": "task.assigned", "run_id": "legacy-syn", "event_id": "L1",
             "task_id": "T-L", "agent_instance_id": "worker-L", "revision": "v1",
             "criteria": criteria, "criteria_text": text, "files": ["deliver/L/"],
             "timestamp": "2026-12-15T11:00:01Z"},
            {"kind": "worker.result", "run_id": "legacy-syn", "event_id": "L2",
             "task_id": "T-L", "agent_instance_id": "worker-L", "revision": "v1",
             "evidence_refs": ["evidence/legacy"], "timestamp": "2026-12-15T11:00:02Z"},
        ]
        for i, c in enumerate(criteria, start=3):
            rows.append({
                "kind": "review.passed", "run_id": "legacy-syn", "event_id": f"L{i}",
                "task_id": "T-L", "agent_instance_id": "worker-L", "revision": "v1",
                "criterion_id": c, "verified": True,
                "evidence_refs": [f"checks/legacy-{c}"],
                "timestamp": "2026-12-15T11:00:03Z",
            })
        rows += [
            {"kind": "worker.stopped", "run_id": "legacy-syn", "event_id": "Lstop",
             "task_id": "T-L", "agent_instance_id": "worker-L", "revision": "v1",
             "confirmed": True, "timestamp": "2026-12-15T11:00:04Z"},
            {"kind": "run.finished", "run_id": "legacy-syn", "event_id": "Lfin",
             "timestamp": "2026-12-15T11:00:05Z"},
        ]
        claim = {
            "status": "PASS", "passed": 3, "total": 3,
            "finished": True, "active": [], "released": ["worker-L"],
            "pending_stop": [], "pending_attribution": [], "ignored": {},
            "stopped": False, "handed_off": [],
            "tasks": {"T-L": "passed"}, "scores": {"worker-L": 100}, "missing": {},
        }
        report = audit(rows, claim)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["ledger_status"], "PASS")
        self.assertEqual(report["delivery_status"], "UNVERIFIED")
        strict = audit(rows, claim, verify_delivery=True, artifact_root=Path(tempfile.mkdtemp()))
        self.assertEqual(strict["delivery_status"], "FAIL")
        self.assertNotEqual(strict["status"], "PASS")

    def test_r04_r05_r06_strict_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, claim, arts, _ = complete_v1(root)
            ok = audit(rows, claim, verify_delivery=True, artifact_root=root)
            self.assertEqual(ok["status"], "PASS")
            self.assertEqual(ok["delivery_status"], "PASS")

            target = root / "deliver" / "A" / "out.txt"
            target.write_bytes(b"A-v1!\n")
            flipped = audit(rows, claim, verify_delivery=True, artifact_root=root)
            self.assertEqual(flipped["delivery_status"], "FAIL")
            self.assertTrue(any("deliver/A/out.txt" in e for e in flipped["errors"]))

            target.write_bytes(b"A-v1\r\n")
            crlf = audit(rows, claim, verify_delivery=True, artifact_root=root)
            self.assertEqual(crlf["delivery_status"], "FAIL")

            target.write_bytes(b"A-v1\n")
            target.unlink()
            missing = audit(rows, claim, verify_delivery=True, artifact_root=root)
            self.assertTrue(any("missing artifact" in e for e in missing["errors"]))

            write(root / "deliver" / "A" / "out.txt", b"A-v1\n")
            write(root / "deliver" / "A" / "extra.txt", b"nope")
            extra = audit(rows, claim, verify_delivery=True, artifact_root=root)
            self.assertTrue(any("unexpected managed artifact" in e for e in extra["errors"]))

            # Mutate file and also patch independent claim to the new digest: still fails
            # because accepted ledger snapshot differs.
            new_hash = write(root / "deliver" / "A" / "out.txt", b"mutated\n")
            (root / "deliver" / "A" / "extra.txt").unlink()
            patched = json.loads(json.dumps(claim))
            patched["artifacts"]["T-A"]["artifacts"]["deliver/A/out.txt"] = new_hash
            both = audit(rows, patched, verify_delivery=True, artifact_root=root)
            self.assertTrue(any("claim snapshot !=" in e for e in both["errors"]))

    def test_r07_duplicate_result_idempotent_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, claim, arts, _ = complete_v1(root)
            # Drop finish/stops for mutation space.
            live = [e for e in rows if e["kind"] not in ("run.finished", "worker.stopped")]
            same = dict(result_event("T-A", "worker-A", "v1", "res-A-again", arts["T-A"], 100))
            state = replay(live + [same])
            self.assertEqual(state["ignored"]["res-A-again"], "duplicate result")
            conflict = dict(result_event(
                "T-A", "worker-A", "v1", "res-A-bad",
                {"deliver/A/out.txt": digest(b"other")}, 101))
            state2 = replay(live + [conflict])
            self.assertIn("conflict", state2["ignored"]["res-A-bad"])

    def test_r08_r09_reopen_and_reverify(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, claim, arts, (ca, cb, cc) = complete_v1(root)
            # Build an unfinished passed stream then reopen A/C.
            body = [e for e in rows if e["kind"] not in ("run.finished", "worker.stopped")]
            state = replay(body)
            self.assertEqual(state["passed"], 24)
            reopen_a = {
                "kind": "task.reopened", "run_id": "syn-pr3", "event_id": "reopen-A",
                "task_id": "T-A", "agent_instance_id": "worker-A",
                "previous_revision": "v1", "clarification_id": "CL-A",
                "reason": "header clarified", "basis": "DEF-1 note",
                "reactivate": True, "seq": 200,
                "occurred_at": "2026-12-15T13:00:00+00:00",
                "recorded_at": "2026-12-15T13:00:01+00:00",
            }
            reopen_c = {
                "kind": "task.reopened", "run_id": "syn-pr3", "event_id": "reopen-C",
                "task_id": "T-C", "agent_instance_id": "worker-C",
                "previous_revision": "v1", "clarification_id": "CL-C",
                "reason": "header clarified", "basis": "DEF-1 note",
                "reactivate": True, "seq": 201,
                "occurred_at": "2026-12-15T13:00:00+00:00",
                "recorded_at": "2026-12-15T13:00:02+00:00",
            }
            mid = replay(body + [reopen_a, reopen_c])
            self.assertEqual(mid["passed"], 8)
            self.assertEqual(mid["tasks"]["T-B"]["status"], "passed")
            self.assertEqual(mid["clarification_followups"], 2)
            # Reopen alone is a clarification follow-up, not a version update.
            self.assertEqual(mid["revision_updates"], 0)
            self.assertEqual(mid["attributed_reworks"], 0)
            self.assertEqual(mid["penalties"], 0)

            # Reply alone is not a new delivery.
            reply_only = body + [reopen_a, reopen_c, {
                "kind": "feedback.replied", "run_id": "syn-pr3", "event_id": "reply-A",
                "task_id": "T-A", "agent_instance_id": "worker-A", "message_id": "m1",
                "clarification_id": "CL-A", "clarification": True, "seq": 202,
            }]
            self.assertNotEqual(replay(reply_only)["tasks"]["T-A"]["status"], "passed")

            ha2 = write(root / "deliver" / "A" / "out.txt", b"A-v2\n")
            hc2 = write(root / "deliver" / "C" / "out.txt", b"C-v2\n")
            art_a2 = {"deliver/A/out.txt": ha2}
            art_c2 = {"deliver/C/out.txt": hc2}
            seq = 203
            delivered = reply_only + [
                result_event("T-A", "worker-A", "v2", "res-A-v2", art_a2, seq),
            ]
            seq += 1
            # Only one criterion accepted -> incomplete.
            partial, seq = pass_all("T-A", "worker-A", "v2", ca[:1], seq, "res-A-v2")
            partial_state = replay(delivered + partial)
            self.assertEqual(partial_state["tasks"]["T-A"]["status"], "review")
            self.assertEqual(partial_state["passed"], 9)
            self.assertEqual(partial_state["revision_updates"], 1)

            full = delivered + [
                result_event("T-C", "worker-C", "v2", "res-C-v2", art_c2, 300),
            ]
            more, seq = pass_all("T-A", "worker-A", "v2", ca, 301, "res-A-v2")
            full += more
            more, seq = pass_all("T-C", "worker-C", "v2", cc, seq, "res-C-v2")
            full += more
            full += [
                {"kind": "worker.stopped", "run_id": "syn-pr3", "event_id": "stop-A2",
                 "task_id": "T-A", "agent_instance_id": "worker-A", "revision": "v2",
                 "confirmed": True, "seq": seq},
                {"kind": "worker.stopped", "run_id": "syn-pr3", "event_id": "stop-B2",
                 "task_id": "T-B", "agent_instance_id": "worker-B", "revision": "v1",
                 "confirmed": True, "seq": seq + 1},
                {"kind": "worker.stopped", "run_id": "syn-pr3", "event_id": "stop-C2",
                 "task_id": "T-C", "agent_instance_id": "worker-C", "revision": "v2",
                 "confirmed": True, "seq": seq + 2},
                {"kind": "run.finished", "run_id": "syn-pr3", "event_id": "fin2", "seq": seq + 3},
            ]
            final = replay(full)
            self.assertEqual(final["passed"], 24)
            self.assertEqual(final["tasks"]["T-A"]["revision"], "v2")
            self.assertEqual(final["tasks"]["T-B"]["revision"], "v1")
            self.assertEqual(final["tasks"]["T-C"]["revision"], "v2")
            # Version updates count only after accepted new-revision worker.result events.
            self.assertEqual(final["revision_updates"], 2)
            self.assertEqual(final["clarification_followups"], 2)
            # First-pass rewards were already granted; score must not be re-boosted past history.
            self.assertEqual(final["agents"]["worker-A"]["score"], 100)
            claim2 = {
                "status": "PASS", "passed": 24, "total": 24,
                "tasks": {"T-A": "passed", "T-B": "passed", "T-C": "passed"},
                "revisions": {"T-A": "v2", "T-B": "v1", "T-C": "v2"},
                "artifacts": {
                    "T-A": {"revision": "v2", "result_event_id": "res-A-v2", "artifacts": art_a2},
                    "T-B": {"revision": "v1", "result_event_id": "res-B-v1", "artifacts": arts["T-B"]},
                    "T-C": {"revision": "v2", "result_event_id": "res-C-v2", "artifacts": art_c2},
                },
            }
            report = audit(full, claim2, verify_delivery=True, artifact_root=root)
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["revisions"], {"T-A": "v2", "T-B": "v1", "T-C": "v2"})

    def test_r10_sealed_and_child_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows, _, _, _ = complete_v1(Path(tmp))
            sealed = rows + [{"kind": "task.reopened", "run_id": "syn-pr3", "event_id": "late",
                              "task_id": "T-A", "agent_instance_id": "worker-A",
                              "previous_revision": "v1", "clarification_id": "CL-X",
                              "reason": "late", "basis": "note", "seq": 999}]
            state = replay(sealed)
            self.assertEqual(state["ignored"]["late"], "run already finished")
            self.assertTrue(state["sealed"])
            child = [
                {"kind": "run.started", "run_id": "syn-pr3-b", "parent_run_id": "syn-pr3",
                 "event_id": "c0", "seq": 1},
                {"kind": "task.assigned", "run_id": "syn-pr3-b", "event_id": "c1",
                 "task_id": "T-A", "agent_instance_id": "worker-A2", "revision": "v2",
                 "criteria": ["A01"], "criteria_text": {"A01": "x"}, "files": ["deliver/A/"],
                 "seq": 2},
            ]
            child_state = replay(child)
            self.assertEqual(child_state["parent_run_id"], "syn-pr3")
            self.assertEqual(child_state["passed"], 0)

    def test_r11_stats_clarification_vs_rework(self):
        rows = [
            {"kind": "run.started", "run_id": "s", "event_id": "0"},
            {"kind": "task.assigned", "run_id": "s", "event_id": "1", "task_id": "t",
             "agent_instance_id": "w", "revision": "v1", "criteria": ["C1"],
             "criteria_text": {"C1": "keep"}, "files": ["a.txt"]},
            {"kind": "worker.result", "run_id": "s", "event_id": "2", "task_id": "t",
             "agent_instance_id": "w", "revision": "v1", "evidence_refs": ["evidence/x"]},
            {"kind": "review.failed", "run_id": "s", "event_id": "3", "task_id": "t",
             "agent_instance_id": "w", "revision": "v1", "criterion_id": "C1",
             "verified": True, "attributed": False, "evidence_refs": ["checks/x"],
             "defect_id": "D1"},
            {"kind": "feedback.generated", "run_id": "s", "event_id": "4", "task_id": "t",
             "agent_instance_id": "w", "clarification": True, "clarification_id": "CL-1",
             "defect_id": "D1", "message_id": "m1"},
            {"kind": "feedback.generated", "run_id": "s", "event_id": "5", "task_id": "t",
             "agent_instance_id": "w", "clarification": True, "clarification_id": "CL-1",
             "defect_id": "D1", "message_id": "m2"},
        ]
        state = replay(rows)
        self.assertEqual(state["reworks"], 1)  # legacy ticket count
        self.assertEqual(state["clarification_followups"], 1)  # unique business id
        self.assertEqual(state["attributed_reworks"], 0)
        self.assertEqual(state["penalties"], 0)
        self.assertEqual(state["pending_attribution"], ["3"])

    def test_r12_seq_rules(self):
        rows = [
            {"kind": "run.started", "run_id": "s", "event_id": "a", "seq": 2},
            {"kind": "task.assigned", "run_id": "s", "event_id": "b", "seq": 1,
             "task_id": "t", "agent_instance_id": "w", "revision": "v1",
             "criteria": ["C1"], "files": []},
        ]
        ordered_ids = [e["event_id"] for e in ordered(rows)]
        self.assertEqual(ordered_ids, ["b", "a"])
        with self.assertRaisesRegex(ValueError, "Conflicting seq"):
            ordered([
                {"kind": "run.started", "run_id": "s", "event_id": "a", "seq": 1},
                {"kind": "task.assigned", "run_id": "s", "event_id": "b", "seq": 1,
                 "task_id": "t", "agent_instance_id": "w"},
            ])
        with self.assertRaisesRegex(ValueError, "Mixed seq"):
            ordered([
                {"kind": "run.started", "run_id": "s", "event_id": "a", "seq": 1},
                {"kind": "task.assigned", "run_id": "s", "event_id": "b",
                 "task_id": "t", "agent_instance_id": "w"},
            ])
        # Legacy timestamp-only stream still replays in file order.
        legacy = [
            {"kind": "run.started", "run_id": "s", "event_id": "a", "timestamp": "2026-12-15T12:00:00Z"},
            {"kind": "task.assigned", "run_id": "s", "event_id": "b", "timestamp": "2026-12-15T12:00:00Z",
             "task_id": "t", "agent_instance_id": "w", "revision": "v1", "criteria": ["C1"], "files": []},
        ]
        self.assertEqual([e["event_id"] for e in ordered(legacy)], ["a", "b"])

    def test_r13_path_guards(self):
        with self.assertRaises(ValueError):
            normalize_relpath(r"C:\Users\fixture\file.txt")
        with self.assertRaises(ValueError):
            normalize_relpath("../secret")
        with self.assertRaises(ValueError):
            normalize_relpath("/tmp/x")
        with self.assertRaises(ValueError):
            normalize_relpath(r"\\server\share\x")
        ok = normalize_relpath(r"deliver\中文 空格\out.txt")
        self.assertEqual(ok, "deliver/中文 空格/out.txt")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root / "deliver" / "中文 空格" / "out.txt", b"ok")
            manifest = validate_manifest({"deliver/中文 空格/out.txt": digest(b"ok")})
            self.assertIn("deliver/中文 空格/out.txt", manifest)

    def test_r14_repack_detects_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, claim, _, _ = complete_v1(root)
            self.assertEqual(audit(rows, claim, verify_delivery=True, artifact_root=root)["status"], "PASS")
            bundle = root / "bundle.zip"
            with zipfile.ZipFile(bundle, "w") as zf:
                for path in root.rglob("*"):
                    if path.is_file() and path != bundle:
                        zf.write(path, path.relative_to(root).as_posix())
            # Mutate after source verification, then unpack elsewhere.
            (root / "deliver" / "A" / "out.txt").write_bytes(b"tampered")
            with zipfile.ZipFile(bundle, "w") as zf:
                for path in root.rglob("*"):
                    if path.is_file() and path.suffix != ".zip":
                        zf.write(path, path.relative_to(root).as_posix())
            out = root / "unpacked"
            out.mkdir()
            with zipfile.ZipFile(bundle, "r") as zf:
                zf.extractall(out)
            report = audit(rows, claim, verify_delivery=True, artifact_root=out)
            self.assertEqual(report["delivery_status"], "FAIL")

    def test_r15_privacy_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "src"
            root.mkdir()
            (root / "events.jsonl").write_text(
                '{"path":"C:/Users/real-person/secret","token":"abc"}\n', encoding="utf-8")
            (root / "claim.json").write_text("{}", encoding="utf-8")
            findings = scan_tree(root)
            self.assertTrue(any(f["category"] == "windows_user_dir" for f in findings))
            blocked = pack_share(root, Path(tmp) / "bad.zip")
            self.assertEqual(blocked["status"], "BLOCKED")
            self.assertFalse((Path(tmp) / "bad.zip").exists())
            clean = Path(tmp) / "clean"
            redact_tree(root, clean, aliases={"real-person": "fixture-user"})
            report = pack_share(clean, Path(tmp) / "good.zip",
                                allowlist=("events.jsonl", "claim.json"))
            self.assertEqual(report["status"], "PASS", report.get("findings"))
            self.assertTrue((Path(tmp) / "good.zip").exists())
            self.assertEqual(scan_zip(Path(tmp) / "good.zip"), [])

    def test_r16_claim_counters_and_bad_revisions_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows, claim, _, _ = complete_v1(Path(tmp))
            bad_penalties = audit(rows, dict(claim, penalties=999),
                                  verify_delivery=True, artifact_root=Path(tmp))
            self.assertNotEqual(bad_penalties["status"], "PASS")
            self.assertTrue(any("penalties" in e for e in bad_penalties["errors"]))
            bad_type = audit(rows, dict(claim, revisions="v1"),
                             verify_delivery=True, artifact_root=Path(tmp))
            self.assertNotEqual(bad_type["status"], "PASS")
            self.assertTrue(any("revisions" in e for e in bad_type["errors"]))
            for bogus in ([], True, None, 3):
                report = audit(rows, dict(claim, revisions=bogus),
                               verify_delivery=True, artifact_root=Path(tmp))
                self.assertNotEqual(report["status"], "PASS")
                self.assertTrue(any("revisions" in e for e in report["errors"]))

    def test_r17_pending_recheck_blocks_finish_and_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, claim, _, (ca, _cb, _cc) = complete_v1(root)
            body = [e for e in rows if e["kind"] not in ("run.finished", "worker.stopped")]
            for e in body:
                if e.get("task_id") == "T-C" and e["kind"] == "task.assigned":
                    e["depends"] = ["T-A"]
            # Finish each upstream task before dependent assignment (matches followup probe).
            body.sort(key=lambda e: {None: 0, "T-A": 1, "T-B": 2, "T-C": 3}[e.get("task_id")])
            for i, e in enumerate(body, 1):
                e["seq"] = i
            self.assertEqual(replay(body)["passed"], 24)
            reopen = {
                "kind": "task.reopened", "run_id": "syn-pr3", "event_id": "reopen-A-dep",
                "task_id": "T-A", "agent_instance_id": "worker-A",
                "previous_revision": "v1", "clarification_id": "CL-DEP",
                "reason": "header change", "basis": "DEF-1",
                "criteria_text": {c: "updated rule " + c for c in ca},
                "seq": 200,
                "occurred_at": "2026-12-15T13:00:00+00:00",
                "recorded_at": "2026-12-15T13:00:01+00:00",
            }
            mid = replay(body + [reopen])
            self.assertEqual(mid["clarification_followups"], 1)
            self.assertEqual(mid["revision_updates"], 0)
            self.assertTrue(mid["tasks"]["T-C"]["pending_recheck"])
            self.assertEqual(mid["pending_recheck"], ["T-C"])
            self.assertEqual(mid["passed"], 8)  # B only; C pending excluded
            art = {"deliver/A/out.txt": write(root / "deliver" / "A" / "out.txt", b"new")}
            after = body + [reopen, result_event("T-A", "worker-A", "v2", "res-A-v2", art, 201)]
            more, _ = pass_all("T-A", "worker-A", "v2", ca, 202, "res-A-v2")
            after = ordered(after + more + [
                {"kind": "run.finished", "event_id": "end-dep", "run_id": "syn-pr3", "seq": 400},
            ])
            state = replay(after)
            claim2 = dict(claim)
            claim2["revisions"] = {"T-A": "v2", "T-B": "v1", "T-C": "v1"}
            claim2["artifacts"] = dict(claim["artifacts"])
            claim2["artifacts"]["T-A"] = {
                "revision": "v2", "result_event_id": "res-A-v2", "artifacts": art,
            }
            result = audit(after, claim2, verify_delivery=True, artifact_root=root)
            self.assertFalse(state["finished"], result)
            self.assertIn("T-C", state["pending_recheck"])
            self.assertNotEqual(result["delivery_status"], "PASS")
            self.assertTrue(any("pending recheck" in e for e in result["errors"]))

    def test_r18_transitive_recheck_unrelated_and_positive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # A→B→C chain plus unrelated T-U; build without seq so list order is authoritative.
            ca, cb, cc = [f"A{i:02d}" for i in range(1, 3)], [f"B{i:02d}" for i in range(1, 3)], [f"C{i:02d}" for i in range(1, 3)]
            ha = write(root / "deliver" / "A" / "out.txt", b"A-v1\n")
            hb = write(root / "deliver" / "B" / "out.txt", b"B-v1\n")
            hc = write(root / "deliver" / "C" / "out.txt", b"C-v1\n")
            hu = write(root / "deliver" / "U" / "out.txt", b"U-v1\n")
            art_a, art_b, art_c, art_u = (
                {"deliver/A/out.txt": ha}, {"deliver/B/out.txt": hb},
                {"deliver/C/out.txt": hc}, {"deliver/U/out.txt": hu},
            )

            def assign(tid, worker, criteria, files, depends, event_id):
                return {
                    "kind": "task.assigned", "run_id": "syn-pr3", "event_id": event_id,
                    "task_id": tid, "agent_instance_id": worker, "revision": "v1",
                    "criteria": criteria, "criteria_text": {c: f"rule {c}" for c in criteria},
                    "files": files, "depends": depends,
                }

            def result(tid, worker, rev, event_id, artifacts):
                return {
                    "kind": "worker.result", "run_id": "syn-pr3", "event_id": event_id,
                    "task_id": tid, "agent_instance_id": worker, "revision": rev,
                    "evidence_refs": [f"evidence/{tid}-{rev}"], "artifacts": artifacts,
                }

            def passes(tid, worker, rev, criteria, result_event_id):
                return [{
                    "kind": "review.passed", "run_id": "syn-pr3",
                    "event_id": f"pass-{tid}-{c}-{rev}",
                    "task_id": tid, "agent_instance_id": worker, "revision": rev,
                    "criterion_id": c, "verified": True,
                    "evidence_refs": [f"checks/{tid}-{c}"],
                    "result_event_id": result_event_id,
                } for c in criteria]

            stream = [
                {"kind": "run.started", "run_id": "syn-pr3", "event_id": "e0"},
                assign("T-U", "worker-U", ["U01"], ["deliver/U/"], [], "eU"),
                result("T-U", "worker-U", "v1", "res-U-v1", art_u),
                *passes("T-U", "worker-U", "v1", ["U01"], "res-U-v1"),
                assign("T-A", "worker-A", ca, ["deliver/A/"], [], "eA"),
                result("T-A", "worker-A", "v1", "res-A-v1", art_a),
                *passes("T-A", "worker-A", "v1", ca, "res-A-v1"),
                assign("T-B", "worker-B", cb, ["deliver/B/"], ["T-A"], "eB"),
                result("T-B", "worker-B", "v1", "res-B-v1", art_b),
                *passes("T-B", "worker-B", "v1", cb, "res-B-v1"),
                assign("T-C", "worker-C", cc, ["deliver/C/"], ["T-B"], "eC"),
                result("T-C", "worker-C", "v1", "res-C-v1", art_c),
                *passes("T-C", "worker-C", "v1", cc, "res-C-v1"),
            ]
            self.assertEqual(replay(stream)["passed"], 7)
            reopen_a = {
                "kind": "task.reopened", "run_id": "syn-pr3", "event_id": "reopen-A-t",
                "task_id": "T-A", "agent_instance_id": "worker-A",
                "previous_revision": "v1", "clarification_id": "CL-T",
                "reason": "chain", "basis": "DEF-chain",
            }
            chained = replay(stream + [reopen_a])
            self.assertEqual(sorted(chained["pending_recheck"]), ["T-B", "T-C"])
            self.assertFalse(chained["tasks"]["T-U"].get("pending_recheck"))
            self.assertEqual(chained["passed"], 1)  # only U remains effective

            ha2 = write(root / "deliver" / "A" / "out.txt", b"A-v2\n")
            hb2 = write(root / "deliver" / "B" / "out.txt", b"B-v2\n")
            hc2 = write(root / "deliver" / "C" / "out.txt", b"C-v2\n")
            art_a2 = {"deliver/A/out.txt": ha2}
            art_b2 = {"deliver/B/out.txt": hb2}
            art_c2 = {"deliver/C/out.txt": hc2}
            flow = stream + [reopen_a, result("T-A", "worker-A", "v2", "res-A-v2t", art_a2)]
            flow += passes("T-A", "worker-A", "v2", ca, "res-A-v2t")
            for tid, worker, clar, art, criteria in (
                ("T-B", "worker-B", "CL-B", art_b2, cb),
                ("T-C", "worker-C", "CL-C", art_c2, cc),
            ):
                flow.append({
                    "kind": "task.reopened", "run_id": "syn-pr3", "event_id": f"reopen-{tid}",
                    "task_id": tid, "agent_instance_id": worker,
                    "previous_revision": "v1", "clarification_id": clar,
                    "reason": "recheck", "basis": "DEP",
                })
                flow.append(result(tid, worker, "v2", f"res-{tid}-v2t", art))
                flow += passes(tid, worker, "v2", criteria, f"res-{tid}-v2t")
            flow += [
                {"kind": "worker.stopped", "run_id": "syn-pr3", "event_id": "stop-A-t",
                 "task_id": "T-A", "agent_instance_id": "worker-A", "revision": "v2",
                 "confirmed": True},
                {"kind": "worker.stopped", "run_id": "syn-pr3", "event_id": "stop-B-t",
                 "task_id": "T-B", "agent_instance_id": "worker-B", "revision": "v2",
                 "confirmed": True},
                {"kind": "worker.stopped", "run_id": "syn-pr3", "event_id": "stop-C-t",
                 "task_id": "T-C", "agent_instance_id": "worker-C", "revision": "v2",
                 "confirmed": True},
                {"kind": "worker.stopped", "run_id": "syn-pr3", "event_id": "stop-U-t",
                 "task_id": "T-U", "agent_instance_id": "worker-U", "revision": "v1",
                 "confirmed": True},
                {"kind": "run.finished", "run_id": "syn-pr3", "event_id": "fin-t"},
            ]
            final = replay(flow)
            self.assertTrue(final["finished"])
            self.assertEqual(final["pending_recheck"], [])
            self.assertEqual(final["passed"], 7)
            claim2 = {
                "status": "PASS", "passed": 7, "total": 7,
                "tasks": {"T-A": "passed", "T-B": "passed", "T-C": "passed", "T-U": "passed"},
                "revisions": {"T-A": "v2", "T-B": "v2", "T-C": "v2", "T-U": "v1"},
                "artifacts": {
                    "T-A": {"revision": "v2", "result_event_id": "res-A-v2t", "artifacts": art_a2},
                    "T-B": {"revision": "v2", "result_event_id": "res-T-B-v2t", "artifacts": art_b2},
                    "T-C": {"revision": "v2", "result_event_id": "res-T-C-v2t", "artifacts": art_c2},
                    "T-U": {"revision": "v1", "result_event_id": "res-U-v1", "artifacts": art_u},
                },
            }
            report = audit(flow, claim2, verify_delivery=True, artifact_root=root)
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["delivery_status"], "PASS")

    def test_r19_reopen_respects_active_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, _, _, _ = complete_v1(root)
            body = [e for e in rows if e["kind"] not in ("run.finished", "worker.stopped")]
            reopen_a = {
                "kind": "task.reopened", "run_id": "syn-pr3", "event_id": "reopen-A1",
                "task_id": "T-A", "agent_instance_id": "worker-A",
                "previous_revision": "v1", "clarification_id": "CL-1",
                "reason": "first", "basis": "note", "seq": 200,
                "occurred_at": "2026-12-15T13:00:00+00:00",
                "recorded_at": "2026-12-15T13:00:01+00:00",
            }
            # Same worker cannot hold two active tasks via a second reopen while A is open.
            reopen_again = dict(reopen_a, event_id="reopen-A2", clarification_id="CL-2", seq=201)
            state = replay(body + [reopen_a, reopen_again])
            self.assertEqual(state["ignored"].get("reopen-A2"),
                             "reopen blocked: need passed task and current owner")
            # Write-scope conflict: reopen C while a conflicting active assignment exists.
            conflict_assign = {
                "kind": "task.assigned", "run_id": "syn-pr3", "event_id": "conflict-X",
                "task_id": "T-X", "agent_instance_id": "worker-X", "revision": "v1",
                "criteria": ["X01"], "criteria_text": {"X01": "rule"},
                "files": ["deliver/C/"], "seq": 202,
                "occurred_at": "2026-12-15T13:00:02+00:00",
                "recorded_at": "2026-12-15T13:00:02+00:00",
            }
            reopen_c = {
                "kind": "task.reopened", "run_id": "syn-pr3", "event_id": "reopen-C-conflict",
                "task_id": "T-C", "agent_instance_id": "worker-C",
                "previous_revision": "v1", "clarification_id": "CL-C",
                "reason": "conflict", "basis": "note", "seq": 203,
                "occurred_at": "2026-12-15T13:00:03+00:00",
                "recorded_at": "2026-12-15T13:00:03+00:00",
            }
            conflicted = replay(body + [reopen_a, conflict_assign, reopen_c])
            self.assertEqual(conflicted["ignored"].get("reopen-C-conflict"),
                             "reopen blocked: write scope conflict")


if __name__ == "__main__":
    unittest.main()
