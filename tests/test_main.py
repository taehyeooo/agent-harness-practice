import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class DoneCommandTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)
        self.run_todo("add", "우유 사기")
        self.run_todo("add", "빨래")

    def run_todo(self, *args):
        env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8"}
        return subprocess.run(
            [sys.executable, "-m", "todo", *args],
            cwd=self.dir, env=env, capture_output=True, encoding="utf-8", timeout=60,
        )

    def test_done_moves_item_to_done_list(self):
        r = self.run_todo("done", "1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "남은 일 1개\n2 [ ] 빨래\n끝낸 일 1개\n1 [x] 우유 사기\n")

    def test_unknown_id_is_reported(self):
        r = self.run_todo("done", "9")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (1, "", "9번 할 일이 없습니다.\n"))

    def test_bad_arguments_show_usage(self):
        before = (self.dir / "todo.json").read_bytes()
        for args in ([], ["빨래"], ["1", "2"]):
            with self.subTest(args):
                r = self.run_todo("done", *args)
                self.assertEqual((r.returncode, r.stdout), (1, ""))
                self.assertIn("python3 -m todo done 1", r.stderr)
                self.assertNotIn("Traceback", r.stderr)
        self.assertEqual((self.dir / "todo.json").read_bytes(), before)
