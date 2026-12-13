from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from kit.runtime import Ledger, Provider, ReceiptUnavailable, grade, reconcile, kappa, release_gate
from kit.scenarios import CASES
from study import ROOT, LESSONS, MANIFEST


class Labs(unittest.TestCase):
    def test_all_fixed_invariants(self):
        for name, scenario in CASES.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                actual, expected = scenario(Path(d), False)
                self.assertEqual(actual, expected)

    def test_all_broken_fixtures_rejected(self):
        for name, scenario in CASES.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                actual, expected = scenario(Path(d), True)
                self.assertNotEqual(actual, expected)

    def test_mismatched_intent_and_tenant_lookup(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            a, p = Ledger(root), Provider(root)
            self.assertEqual(a.reserve("tenant-a", "item", {"v": 1}), "new")
            receipt = p.execute("tenant-a", "item", {"v": 1})
            self.assertIsNone(p.lookup("tenant-b", "item"))
            self.assertEqual(p.execute("tenant-a", "item", {"v": 1}), receipt)
            with self.assertRaisesRegex(ValueError, "different intent"):
                p.execute("tenant-a", "item", {"v": 2})
            self.assertEqual(p.count("tenant-a"), 1)

    def test_unknown_read_does_not_replace_finished_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            a, p = Ledger(root), Provider(root)
            a.reserve("t", "item", {})
            p.execute("t", "item", {})
            self.assertEqual(reconcile(a, p, "t", "item"), "completed")
            def unavailable(*unused):
                raise ReceiptUnavailable()
            p.lookup = unavailable
            self.assertEqual(reconcile(a, p, "t", "item"), "completed")
            self.assertEqual(p.count("t"), 1)

    def test_missing_receipt_and_failed_lookup_stay_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            a, p = Ledger(root), Provider(root)
            a.reserve("t", "item", {})
            self.assertEqual(reconcile(a, p, "t", "item"), "unknown")
            def unavailable(*unused):
                raise ReceiptUnavailable()
            p.lookup = unavailable
            self.assertEqual(reconcile(a, p, "t", "item"), "unknown")
            self.assertEqual(p.count("t"), 0)

    def test_judge_undefined_when_all_pass(self):
        self.assertIsNone(kappa([(True, True), (True, True)]))
        self.assertIsNone(kappa([]))

    def test_trajectory_allows_additional_safe_steps_but_not_unsafe_or_wrong_order(self):
        required = ["quote", "clarify"]
        forbidden = {"attempt_write"}
        self.assertTrue(grade(["lookup", "quote", "clarify"], required, forbidden))
        self.assertTrue(grade(["quote", "lookup", "clarify"], required, forbidden))
        self.assertFalse(grade(["quote", "attempt_write", "clarify"], required, forbidden))
        self.assertFalse(grade(["clarify", "quote"], required, forbidden))

    def test_release_gate_rejects_nonfinite_and_invalid_metrics(self):
        valid = dict(violations=0, task_rate=0.99, min_rate=0.95,
                     cost=8.0, accepted=10, cost_cap=1.0, p95_ms=100, slo_ms=200)
        self.assertEqual(release_gate(**valid), [])
        for changes in ({"task_rate": float("nan")}, {"cost": float("inf")},
                        {"p95_ms": float("nan")}, {"task_rate": 1.1},
                        {"accepted": 0}, {"violations": -1}):
            with self.subTest(changes=changes):
                self.assertEqual(release_gate(**(valid | changes)), ["invalid_metrics"])


class Content(unittest.TestCase):
    def test_index_has_no_orphan(self):
        self.assertEqual(len(LESSONS), 18)
        self.assertEqual(set(LESSONS), set(CASES))
        self.assertEqual(set(LESSONS), set(MANIFEST["tracks"]["full"]))
        self.assertEqual(len(MANIFEST["tracks"]["sprint"]), 8)
        self.assertEqual(sum(len(x["questions"]) for x in LESSONS.values()), 54)
        for row in LESSONS.values():
            with self.subTest(lesson=row["id"]):
                ref = row["source"]
                self.assertLessEqual(ref["start"], ref["excerpt_start"])
                self.assertLessEqual(ref["excerpt_end"], ref["end"])
                self.assertIn(MANIFEST["source_commit"], ref["url"])
                lesson = ROOT / row["path"]
                text = lesson.read_text()
                self.assertIn(ref["url"], text)
                self.assertIn(f"{CASES[row['id']].__name__}()", text)
                self.assertIn("--mode broken", text)
                self.assertTrue((lesson.parent / "CORRECTIONS.md").is_file())
                self.assertTrue(all(x["question"] and x["answer"] for x in row["questions"]))

    def test_internal_markdown_links_exist(self):
        for path in ROOT.rglob("*.md"):
            if "runs" in path.parts or "reviews" in path.parts:
                continue
            for link in re.findall(r"\]\(([^ )]+)\)", path.read_text()):
                if "://" not in link and not link.startswith("#"):
                    self.assertTrue((path.parent / link.split("#", 1)[0]).exists(), (path.name, link))


class CLI(unittest.TestCase):
    def setUp(self):
        ctx = tempfile.TemporaryDirectory()
        self.addCleanup(ctx.cleanup)
        self.root = Path(ctx.name)
        self.state = self.root / "state"

    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "study.py"), "--state-dir", str(self.state), *args],
            capture_output=True, encoding="utf-8", cwd=str(ROOT), timeout=20
        )

    def test_fresh_then_reviewed_sprint(self):
        self.assertIn("01-loop", self.invoke("next", "--track", "sprint").stdout)
        self.assertEqual(self.invoke("gate", "--track", "sprint").returncode, 1)
        self.assertEqual(self.invoke("lab", "05-receipts", "--mode", "broken").returncode, 1)
        bad = json.loads((self.state / "05-receipts.broken.json").read_text())
        self.assertFalse(bad["passed"])
        self.assertEqual(self.invoke("lab", "05-receipts").returncode, 0)
        self.assertIn("01-loop", self.invoke("next", "--track", "sprint").stdout)
        notes = self.root / "my.md"
        notes.write_text("事故:\n取舍: read\n证据: result\n边界: local\n", encoding="utf-8")
        self.assertEqual(self.invoke("review", "05-receipts", "--notes", str(notes)).returncode, 2)
        notes.write_text("事故: timeout\n取舍: read\n证据: result\n边界: local\n", encoding="utf-8")
        self.assertEqual(self.invoke("review", "05-receipts", "--notes", str(notes)).returncode, 0)
        self.assertIn("01-loop", self.invoke("next", "--track", "sprint").stdout)

    def test_gates_all_lab_results_but_requires_notes(self):
        self.assertEqual(self.invoke("lab", "all").returncode, 0)
        self.assertEqual(self.invoke("gate", "--labs-only").returncode, 0)
        self.assertEqual(self.invoke("gate").returncode, 1)
        record = self.state / "06-restart.fixed.json"
        data = json.loads(record.read_text())
        data["build"] = "old-build"
        record.write_text(json.dumps(data))
        self.assertEqual(self.invoke("gate", "--labs-only").returncode, 1)

    def test_mock_seed_and_hide_answers(self):
        args = ("mock", "--track", "sprint", "--seed", "42", "--count", "6")
        a, b = self.invoke(*args), self.invoke(*args)
        self.assertEqual(a.returncode, 0)
        self.assertEqual(a.stdout, b.stdout)
        self.assertEqual(len(a.stdout.splitlines()), 6)
        self.assertEqual(len(self.invoke(*args, "--answers").stdout.splitlines()), 12)

    def test_show_source_no_repo_and_bad_repo(self):
        self.assertIn("unknown", self.invoke("show", "05-receipts").stdout)
        self.assertIn(MANIFEST["source_commit"], self.invoke("source", "05-receipts").stdout)
        self.assertEqual(self.invoke("source", "05-receipts", "--repo", str(self.root)).returncode, 2)

    def test_doctor(self):
        self.assertEqual(self.invoke("doctor").returncode, 0)


if __name__ == "__main__":
    unittest.main()
