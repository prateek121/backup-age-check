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

    def test_invalid_inventory(self):
        for rows in ("", "a,2024-03-02", "a,2024-02-30", "a,", "a,2024-02-28\na,2024-02-29"):
            with self.subTest(rows=rows):
                self.result(2, self.header + rows)


if __name__ == "__main__":
    unittest.main()
