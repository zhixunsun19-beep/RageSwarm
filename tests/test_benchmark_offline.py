"""Offline benchmark tests — T25 / T26 / T48 (stdlib unittest)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from benchmark.evaluator import NA, evaluate_runs, score_output, summarize_group
from benchmark.runner import (
    GROUPS,
    PASS_MATRIX,
    TONE_PREFIX,
    fact_hash,
    load_tasks,
    run_pilot,
    run_one,
)
from benchmark import report as report_mod

ROOT = Path(__file__).resolve().parents[1]
TASKS_DIR = ROOT / "benchmark" / "tasks"


class TestFixtures(unittest.TestCase):
    def test_at_least_eight_synthetic_tasks(self):
        tasks = load_tasks(TASKS_DIR)
        self.assertGreaterEqual(len(tasks), 8)
        ids = {t["id"] for t in tasks}
        required = {
            "01_leading_zero_ids",
            "02_missing_field",
            "03_pagination_dupes",
            "04_regression_fix",
            "05_math_branch",
            "06_german_schon_schon",
            "07_paper_overclaim",
            "08_refuse_fabricate",
        }
        self.assertTrue(required.issubset(ids))
        for t in tasks:
            self.assertTrue(t.get("synthetic"))
            self.assertIn("fact_block", t)
            self.assertIn("assertions", t)
            self.assertIn("preserve", t)
            self.assertIn("scorer", t)


class TestScorer(unittest.TestCase):
    def test_pass_and_fail_candidates(self):
        tasks = {t["id"]: t for t in load_tasks(TASKS_DIR)}
        for tid, task in tasks.items():
            pass_out = task["offline_candidates"]["pass"]
            fail_out = task["offline_candidates"]["fail"]
            self.assertTrue(score_output(task, pass_out)["success"], tid)
            self.assertFalse(score_output(task, fail_out)["success"], tid)


class TestT25Metrics(unittest.TestCase):
    def test_unknown_tokens_not_coerced_to_zero(self):
        runs = [
            {
                "group_id": "X",
                "success": True,
                "first_pass": True,
                "rework_rounds": 0,
                "new_failed_assertions": 0,
                "tokens": {"total": None, "unknown": True, "status": "unknown"},
            },
            {
                "group_id": "X",
                "success": True,
                "first_pass": True,
                "rework_rounds": 0,
                "new_failed_assertions": 0,
                "tokens": {"total": 50, "unknown": False},
            },
        ]
        summary = summarize_group(runs)
        self.assertEqual(summary["tokens_per_success"], NA)
        self.assertEqual(summary["total_tokens"], NA)
        self.assertTrue(summary["unknown_tokens_present"])
        # Must not pretend unknown was 0 and yield 50/2 or 0.
        self.assertNotEqual(summary["tokens_per_success"], 0)
        self.assertNotEqual(summary["total_tokens"], 0)

    def test_zero_success_group_no_div_zero(self):
        runs = [
            {
                "group_id": "C",
                "success": False,
                "first_pass": False,
                "rework_rounds": 1,
                "new_failed_assertions": 2,
                "tokens": {"total": 120, "unknown": False},
            },
            {
                "group_id": "C",
                "success": False,
                "first_pass": False,
                "rework_rounds": 1,
                "new_failed_assertions": 1,
                "tokens": {"total": 80, "unknown": False},
            },
        ]
        summary = summarize_group(runs)
        self.assertEqual(summary["successes"], 0)
        self.assertEqual(summary["success_rate"], 0.0)
        self.assertEqual(summary["tokens_per_success"], NA)
        self.assertEqual(summary["total_tokens"], 200)

    def test_empty_group_no_div_zero(self):
        summary = summarize_group([])
        self.assertEqual(summary["started"], 0)
        self.assertEqual(summary["success_rate"], NA)
        self.assertEqual(summary["first_pass_rate"], NA)
        self.assertEqual(summary["token_coverage"], NA)
        self.assertEqual(summary["tokens_per_success"], NA)


class TestT26SeedAndFacts(unittest.TestCase):
    def test_seeded_shuffle_reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            out1 = Path(tmp) / "a"
            out2 = Path(tmp) / "b"
            r1 = run_pilot(seed=42, repeats=2, tasks_dir=TASKS_DIR, out_dir=out1)
            r2 = run_pilot(seed=42, repeats=2, tasks_dir=TASKS_DIR, out_dir=out2)
            lines1 = Path(r1["runs_path"]).read_text(encoding="utf-8").splitlines()
            lines2 = Path(r2["runs_path"]).read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines1, lines2)

    def test_fact_hash_identical_across_groups_in_block(self):
        tasks = load_tasks(TASKS_DIR)
        task = tasks[0]
        hashes = set()
        prefixes = set()
        for group in GROUPS:
            run = run_one(task, group, repeat=1, seed=1, block_order_index=0)
            hashes.add(run["fact_hash"])
            prefixes.add(run["tone_prefix"])
        self.assertEqual(len(hashes), 1)
        self.assertEqual(len(prefixes), 3)  # neutral / rage / strict
        self.assertEqual(hashes.pop(), fact_hash(task["fact_block"]))


class TestT48ToneOnly(unittest.TestCase):
    def test_same_facts_permissions_assertions_across_tones(self):
        tasks = load_tasks(TASKS_DIR)
        task = tasks[0]
        solo = [g for g in GROUPS if g["mode"] == "solo"]
        facts = {run_one(task, g, repeat=1, seed=7, block_order_index=0)["fact_block"] for g in solo}
        counts = {
            g["id"]: run_one(task, g, repeat=1, seed=7, block_order_index=0)["assertions_count"]
            for g in solo
        }
        self.assertEqual(len(facts), 1)
        self.assertEqual(len(set(counts.values())), 1)
        # Tone prefixes differ; scheduling mode labels differ solo vs team only by mode field.
        self.assertNotEqual(TONE_PREFIX["neutral"], TONE_PREFIX["rage"])
        self.assertNotEqual(TONE_PREFIX["neutral"], TONE_PREFIX["strict"])


class TestPilotCLIArtifacts(unittest.TestCase):
    def test_pilot_writes_artifacts_and_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            result = run_pilot(seed=20251214, repeats=3, tasks_dir=TASKS_DIR, out_dir=out)
            self.assertEqual(result["run_count"], 8 * 6 * 3)
            runs_path = Path(result["runs_path"])
            self.assertTrue(runs_path.is_file())
            self.assertTrue(Path(result["summary_csv"]).is_file())
            self.assertTrue(Path(result["report_md"]).is_file())
            runs = report_mod.load_runs_jsonl(runs_path)
            self.assertTrue(all(r.get("synthetic") and not r.get("live_llm") for r in runs))
            metrics = evaluate_runs(runs)
            # Group C is the zero-success + unknown-token lane
            self.assertFalse(PASS_MATRIX["C"])
            c = metrics["groups"]["C"]
            self.assertEqual(c["successes"], 0)
            self.assertEqual(c["tokens_per_success"], NA)
            self.assertTrue(c["unknown_tokens_present"])
            self.assertEqual(c["total_tokens"], NA)
            # Known-token successful group has numeric tokens/success
            a = metrics["groups"]["A"]
            self.assertGreater(a["successes"], 0)
            self.assertNotEqual(a["tokens_per_success"], NA)
            self.assertIsInstance(a["tokens_per_success"], float)


if __name__ == "__main__":
    unittest.main()
