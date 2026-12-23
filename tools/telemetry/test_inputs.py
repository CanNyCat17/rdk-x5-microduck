"""Check the public CLI's diagnostics as seen by a user, without changing the fixture."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parent


class BadInput(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((BASE.parents[1] / "milestone_telemetry.json").read_text(encoding="utf-8-sig"))

    def check_message(self, message):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "样本 副本.json"
            path.write_text(json.dumps(self.data), encoding="utf-8")
            p = subprocess.run([sys.executable, str(BASE / "duck_log_review.py"), str(path), "--json"],
                               env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                               capture_output=True, encoding="utf-8", timeout=15)
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertEqual(p.stdout, "")
            self.assertIn(message, p.stderr)

    def test_duplicate_frame(self):
        rows = self.data["telemetry"]
        rows[1]["frame"] = rows[0]["frame"]
        self.check_message("telemetry[1] 帧号重复、乱序或时间异常")

    def test_missing_neck_actual(self):
        del self.data["telemetry"][2]["neck_actual"]
        self.check_message("telemetry[2] 的 neck_actual 需要整数")


class PublishedSample(unittest.TestCase):
    def test_from_unrelated_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "Duck 复测"
            cmd = [sys.executable, "-B", str(BASE / "plot_phases.py"), "--out", str(out)]
            opts = dict(cwd=tmp, capture_output=True, encoding="utf-8", timeout=20,
                        env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            result = subprocess.run(cmd, **opts)
            self.assertEqual(result.returncode, 0, result.stderr)
            for name in ["summary.json", "phases.csv", "telemetry.svg"]:
                self.assertEqual((out / name).read_bytes(), (BASE / "examples" / name).read_bytes())
            self.assertEqual(subprocess.run(cmd, **opts).returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
