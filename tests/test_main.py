import os
import pty
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class CommandTest(unittest.TestCase):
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

    def test_undo_moves_item_back_to_left_list(self):
        self.run_todo("done", "1")
        r = self.run_todo("undo", "1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "남은 일 2개\n1 [ ] 우유 사기\n2 [ ] 빨래\n")

    def test_remove_deletes_item_from_list(self):
        r = self.run_todo("remove", "1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "남은 일 1개\n2 [ ] 빨래\n")

    def test_unknown_id_is_reported(self):
        for command in ("done", "undo", "remove"):
            with self.subTest(command):
                r = self.run_todo(command, "9")
                self.assertEqual((r.returncode, r.stdout, r.stderr), (1, "", "9번 할 일이 없습니다.\n"))

    def test_bad_arguments_show_usage(self):
        before = (self.dir / "todo.json").read_bytes()
        for command in ("done", "undo", "remove"):
            for args in ([], ["빨래"], ["1", "2"]):
                with self.subTest(command=command, args=args):
                    r = self.run_todo(command, *args)
                    self.assertEqual((r.returncode, r.stdout), (1, ""))
                    self.assertIn(f"python3 -m todo {command} 1", r.stderr)
                    self.assertNotIn("Traceback", r.stderr)
        self.assertEqual((self.dir / "todo.json").read_bytes(), before)

    def test_add_with_due_shows_overdue_without_color_codes(self):
        self.run_todo("add", "청소", "--due", "9999-12-31")
        r = self.run_todo("add", "--due", "2000-1-2", "방", "정리")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout,
            "남은 일 4개\n1 [ ] 우유 사기\n2 [ ] 빨래\n"
            "3 [ ] 청소 (마감 9999-12-31)\n4 [ ] 방 정리 (마감 2000-01-02, 지남)\n",
        )

    def test_bad_due_is_reported_and_adds_nothing(self):
        before = (self.dir / "todo.json").read_bytes()
        for due in ([], ["내일"], ["2026-02-30"], [""]):
            with self.subTest(due):
                r = self.run_todo("add", "청소", "--due", *due)
                self.assertEqual((r.returncode, r.stdout), (1, ""))
                self.assertIn("--due 2026-12-31", r.stderr)
                self.assertNotIn("Traceback", r.stderr)
        self.assertEqual((self.dir / "todo.json").read_bytes(), before)

    def test_blank_title_is_reported_and_adds_nothing(self):
        before = (self.dir / "todo.json").read_bytes()
        for args in ([], [""], [" \n"], ["--due", "2026-12-31"], ["", " "]):
            with self.subTest(args):
                r = self.run_todo("add", *args)
                self.assertEqual((r.returncode, r.stdout), (1, ""))
                self.assertIn('python3 -m todo add "할 일 제목"', r.stderr)
                self.assertNotIn("Traceback", r.stderr)
        self.assertEqual((self.dir / "todo.json").read_bytes(), before)

    def test_terminal_shows_overdue_in_red_unless_no_color(self):
        self.run_todo("add", "청소", "--due", "2000-01-02")
        for no_color, expected in (("", True), ("1", False)):
            with self.subTest(no_color=no_color):
                master, slave = pty.openpty()
                self.addCleanup(os.close, master)
                self.addCleanup(os.close, slave)
                env = {
                    **os.environ, "PYTHONPATH": str(ROOT),
                    "PYTHONIOENCODING": "utf-8", "NO_COLOR": no_color,
                }
                subprocess.run(
                    [sys.executable, "-m", "todo"],
                    cwd=self.dir, env=env, stdout=slave, check=True, timeout=60,
                )
                out = os.read(master, 4096).decode("utf-8")
                self.assertIn("3 [ ] 청소 (마감 2000-01-02, 지남)", out)
                self.assertEqual("\033[31m" in out, expected)
