import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CommandTests(unittest.TestCase):
    def invoke(self, *files):
        with tempfile.TemporaryDirectory() as temp:
            paths = []
            for index, content in enumerate(files):
                path = Path(temp) / str(index)
                path.write_text(content, encoding="utf-8")
                paths.append(str(path))
            if len(paths) == 2:
                paths.insert(1, "--expected")
            return subprocess.run([sys.executable, str(Path(__file__).with_name("tool.py")),
                                   *paths, *self.flags], capture_output=True, text=True, timeout=10)

    def result(self, code, *files):
        run = self.invoke(*files)
        self.assertEqual(run.returncode, code, run.stderr + run.stdout)
        if code == 2:
            self.assertTrue(run.stderr)
            self.assertFalse(run.stdout)
        else:
            return json.loads(run.stdout)

    flags = ["--max-days", "2", "--as-of", "2024-03-01"]
    header = "system,last_success\n"

    def test_leap_day_boundary(self):
        self.assertEqual(self.result(0, self.header + "db,2024-02-28\n"), {"stale": []})

    def test_two_stale_sorted(self):
        result = self.result(1, self.header + "z,2024-02-27\na,2024-02-26\n")
        self.assertEqual(result["stale"], [{"system": "a", "age_days": 4},
                                           {"system": "z", "age_days": 3}])

    def test_fresh_export_omits_systems(self):
        export = self.header + "db,2024-02-29\n"
        self.assertEqual(self.result(0, export), {"stale": []})
        report = self.result(1, export, "system\ndb\nweb\napi\n")
        self.assertEqual(report, {"stale": [], "missing": ["api", "web"]})

    def test_expected_is_a_minimum(self):
        export = self.header + "db,2024-02-29\nother,2024-03-01\n"
        self.assertEqual(self.result(0, export, "system,owner\n db ,ops\n"),
                         {"stale": [], "missing": []})
        report = self.result(1, export + "old,2024-02-26\n", "system\nDB\n")
        self.assertEqual(report, {"stale": [{"system": "old", "age_days": 4}],
                                  "missing": ["DB"]})

    def test_invalid_expected(self):
        for roster in ("system\n", "name\ndb", "system\ndb\n db ", "system\n  ", "system\na,b"):
            with self.subTest(roster=roster):
                self.result(2, self.header + "db,2024-02-29\n", roster)

    def test_reused_name_and_renamed_system(self):
        export = "system,asset_id,last_success\npayroll,old,2024-03-01\norders-old,b,2024-03-01\n"
        roster = "system,asset_id\npayroll,new\norders,b\n"
        self.assertEqual(self.result(1, export, roster)["missing"], ["orders"])
        self.flags = self.flags + ["--id-column", "asset_id"]
        self.assertEqual(self.result(1, export, roster), {"stale": [], "missing": ["new"]})

    def test_custom_id_validation_and_output(self):
        self.flags = self.flags + ["--id-column", "asset_id"]
        export = "asset_id,last_success\na,2024-02-26\n"
        self.assertEqual(self.result(1, export)["stale"], [{"system": "a", "age_days": 4}])
        self.result(2, export, "system\na")
        self.result(2, self.header + "a,2024-03-01")
        self.result(2, export + "a,2024-02-29")
        self.result(2, export, "asset_id\na\na")
        self.flags = ["--max-days", "2", "--id-column", "last_success"]
        self.result(2, export)

    def test_invalid_inventory(self):
        for rows in ("", "a,2024-03-02", "a,2024-02-30", "a,", "a,2024-02-28\na,2024-02-29"):
            with self.subTest(rows=rows):
                self.result(2, self.header + rows)


if __name__ == "__main__":
    unittest.main()
