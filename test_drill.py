"""Cross-check the backup CSV against a saved Restore Manifest Check report."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DRILL = ROOT / "examples" / "drill"


class DrillTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.report = json.loads((DRILL / "report.json").read_text())

    def review(self, code, *, paired=True, expected=None, limit=2):
        args = [sys.executable, str(ROOT / "tool.py"), str(DRILL / "backups.csv"),
                "--expected", str(expected or DRILL / "expected.csv"),
                "--max-days", str(limit), "--as-of", "2026-04-10"]
        if paired:
            report = self.folder / "report.json"
            report.write_text(json.dumps(self.report), encoding="utf-8")
            args.extend(["--drill-report", str(report)])
        result = subprocess.run(args, cwd=self.folder, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertTrue(result.stderr)
            self.assertFalse(result.stdout)
        else:
            return json.loads(result.stdout)

    def test_recent_backups_with_one_missing_drill(self):
        self.assertEqual(self.review(0, paired=False), {"stale": [], "missing": []})
        self.assertEqual(self.review(1), {
            "stale": [], "missing": [],
            "drill_findings": [{"system": "docs", "flags": ["missing_restore"]}],
        })

    def test_clean_or_failed_drill_and_stale_csv(self):
        self.report["systems"][1] = dict(self.report["systems"][0], system="docs")
        self.assertEqual(self.review(0)["drill_findings"], [])
        flags = ["stale_restore", "failed_restore"]
        self.report["systems"][1].update(flags=flags, restore_at="2026-04-01T00:00:00+00:00",
                                        restore_age_days=9)
        result = self.review(1, limit=0)
        self.assertEqual([item["system"] for item in result["stale"]], ["billing", "docs"])
        self.assertEqual(result["drill_findings"], [{"system": "docs", "flags": flags}])

    def test_unreported_systems_include_expected_only(self):
        self.report["systems"].pop()
        expected = self.folder / "expected.csv"
        expected.write_text("system\nbilling\ndocs\npayroll\n")
        result = self.review(1, expected=expected)
        self.assertEqual(result["missing"], ["payroll"])
        self.assertEqual(result["drill_findings"], [
            {"system": name, "flags": ["missing_drill_record"]} for name in ("docs", "payroll")
        ])

    def test_other_dates_or_invalid_scope(self):
        original = self.report
        billing, docs = original["systems"]
        for invalid in ([], dict(original, as_of="2026-04-09"), dict(original, systems=[]),
                        dict(original, systems=[billing, billing]),
                        dict(original, systems=[dict(docs, system="other")])):
            with self.subTest(invalid=invalid):
                self.report = invalid
                self.review(2)

    def test_incomplete_or_inconsistent_evidence(self):
        billing, docs = self.report["systems"]
        for invalid in (dict(docs, flags=[]), dict(docs, flags="missing_restore"),
                        dict(docs, flags=[None]), dict(billing, restore_age_days=True),
                        dict(billing, restore_age_days=2), dict(billing, restore_at="2026-04-07"),
                        dict(billing, flags=["missing_snapshot"])):
            with self.subTest(invalid=invalid):
                self.report["systems"] = [invalid]
                self.review(2)
