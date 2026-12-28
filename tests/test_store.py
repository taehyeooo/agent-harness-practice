import json
import multiprocessing
import os
import signal
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from todo import store

CTX = multiprocessing.get_context("spawn")
WAIT = 60


def add_together(barrier, path, title):
    barrier.wait(WAIT)
    store.add(path, title)


def done_together(barrier, path, id):
    barrier.wait(WAIT)
    store.done(path, id)


def undo_together(barrier, path, id):
    barrier.wait(WAIT)
    store.undo(path, id)


def remove_together(barrier, path, id):
    barrier.wait(WAIT)
    store.remove(path, id)


def add_and_die(path, name):
    """store가 os의 name 함수를 부르는 순간 자기 프로세스를 강제로 끝낸다."""
    def die(*args, **kwargs):
        os.kill(os.getpid(), signal.SIGKILL)

    with mock.patch.object(store.os, name, die):
        store.add(path, "쓰다가 꺼짐")


class StoreTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)
        self.path = self.dir / "t.json"

    def test_add_one(self):
        item = store.add(self.path, "우유 사기")
        self.assertEqual(item, {"id": 1, "title": "우유 사기", "done": False})
        self.assertEqual(store.load(self.path), [item])

    def test_file_format_is_kept(self):
        store.add(self.path, "우유 사기")
        self.assertEqual(
            self.path.read_text(encoding="utf-8"),
            '[{"id": 1, "title": "우유 사기", "done": false}]',
        )
        self.assertEqual([p.name for p in self.dir.iterdir()], ["t.json"])

    def test_add_with_due(self):
        item = store.add(self.path, "빨래", date(2026, 12, 31))
        self.assertEqual(item, {"id": 1, "title": "빨래", "done": False, "due": "2026-12-31"})
        self.assertEqual(store.load(self.path), [item])
        self.assertEqual(store.done(self.path, 1)["due"], "2026-12-31")

    def test_concurrent_adds_keep_every_item(self):
        n = 20
        barrier = CTX.Barrier(n)
        titles = [f"할 일 {i}" for i in range(n)]
        procs = [CTX.Process(target=add_together, args=(barrier, self.path, t)) for t in titles]
        for p in procs:
            p.start()
        for p in procs:
            p.join(WAIT)
        self.assertEqual([p.exitcode for p in procs], [0] * n)
        items = store.load(self.path)
        self.assertEqual([i["id"] for i in items], list(range(1, n + 1)))
        self.assertCountEqual([i["title"] for i in items], titles)

    def test_killed_while_writing_keeps_old_content(self):
        store.add(self.path, "처음")
        before = self.path.read_bytes()
        for name in ("fsync", "replace"):
            with self.subTest(name):
                p = CTX.Process(target=add_and_die, args=(self.path, name))
                p.start()
                p.join(WAIT)
                self.assertEqual(p.exitcode, -signal.SIGKILL)
                self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(store.add(self.path, "다음")["id"], 2)
        self.assertEqual([i["title"] for i in store.load(self.path)], ["처음", "다음"])
        self.assertEqual([p.name for p in self.dir.iterdir()], ["t.json"])

    def test_symlink_and_mode_are_kept(self):
        self.path.write_text(json.dumps([]), encoding="utf-8")
        self.path.chmod(0o600)
        link = self.dir / "link.json"
        link.symlink_to(self.path)
        store.add(link, "링크로 추가")
        self.assertTrue(link.is_symlink())
        self.assertEqual(len(store.load(self.path)), 1)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    @unittest.skipIf(os.geteuid() == 0, "root는 읽기 전용 파일에도 쓸 수 있다")
    def test_read_only_file_is_not_changed(self):
        store.add(self.path, "처음")
        before = self.path.read_bytes()
        self.path.chmod(0o444)
        with self.assertRaises(PermissionError):
            store.add(self.path, "막혀야 함")
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual([p.name for p in self.dir.iterdir()], ["t.json"])
        self.path.chmod(0o644)
        self.assertEqual(store.add(self.path, "다음")["id"], 2)

    def test_leftover_read_only_temp_does_not_block_add(self):
        tmp = self.dir / ".t.json.tmp"
        tmp.write_text("쓰다 만 내용", encoding="utf-8")
        tmp.chmod(0o444)
        store.add(self.path, "다음")
        self.assertEqual([i["title"] for i in store.load(self.path)], ["다음"])
        self.assertEqual([p.name for p in self.dir.iterdir()], ["t.json"])

    def test_temp_symlink_is_not_followed(self):
        other = self.dir / "other.txt"
        other.write_text("그대로", encoding="utf-8")
        (self.dir / ".t.json.tmp").symlink_to(other)
        store.add(self.path, "추가")
        self.assertEqual(other.read_text(encoding="utf-8"), "그대로")
        self.assertFalse(self.path.is_symlink())
        self.assertEqual(len(store.load(self.path)), 1)

    def test_done_marks_only_that_item(self):
        for title in ("우유 사기", "빨래", "청소"):
            store.add(self.path, title)
        item = store.done(self.path, 2)
        self.assertEqual(item, {"id": 2, "title": "빨래", "done": True})
        self.assertEqual([i["done"] for i in store.load(self.path)], [False, True, False])

    def test_done_twice_stays_done(self):
        store.add(self.path, "빨래")
        store.done(self.path, 1)
        before = self.path.read_bytes()
        self.assertTrue(store.done(self.path, 1)["done"])
        self.assertEqual(self.path.read_bytes(), before)

    def test_done_unknown_id_changes_nothing(self):
        with self.assertRaises(KeyError):
            store.done(self.path, 1)
        self.assertFalse(self.path.exists())
        store.add(self.path, "빨래")
        before = self.path.read_bytes()
        for id in (0, -1, 2):
            with self.subTest(id), self.assertRaises(KeyError):
                store.done(self.path, id)
        self.assertEqual(self.path.read_bytes(), before)

    def test_concurrent_done_keeps_every_mark(self):
        n = 10
        for i in range(n):
            store.add(self.path, f"할 일 {i}")
        barrier = CTX.Barrier(n)
        procs = [CTX.Process(target=done_together, args=(barrier, self.path, i + 1)) for i in range(n)]
        for p in procs:
            p.start()
        for p in procs:
            p.join(WAIT)
        self.assertEqual([p.exitcode for p in procs], [0] * n)
        self.assertEqual([i["done"] for i in store.load(self.path)], [True] * n)

    def test_undo_unmarks_only_that_item(self):
        for title in ("우유 사기", "빨래", "청소"):
            store.add(self.path, title, date(2026, 12, 31))
        for id in (1, 2):
            store.done(self.path, id)
        item = store.undo(self.path, 2)
        self.assertEqual(item, {"id": 2, "title": "빨래", "done": False, "due": "2026-12-31"})
        items = store.load(self.path)
        self.assertEqual(items[1], item)
        self.assertEqual([i["done"] for i in items], [True, False, False])

    def test_undo_left_item_changes_nothing(self):
        store.add(self.path, "빨래")
        before = self.path.read_bytes()
        self.assertFalse(store.undo(self.path, 1)["done"])
        self.assertEqual(self.path.read_bytes(), before)

    def test_undo_unknown_id_changes_nothing(self):
        with self.assertRaises(KeyError):
            store.undo(self.path, 1)
        self.assertFalse(self.path.exists())
        store.add(self.path, "빨래")
        store.done(self.path, 1)
        before = self.path.read_bytes()
        for id in (0, -1, 2):
            with self.subTest(id), self.assertRaises(KeyError):
                store.undo(self.path, id)
        self.assertEqual(self.path.read_bytes(), before)

    def test_concurrent_undo_loses_nothing(self):
        n = 10
        for i in range(n):
            store.add(self.path, f"할 일 {i}")
            store.done(self.path, i + 1)
        barrier = CTX.Barrier(n)
        procs = [CTX.Process(target=undo_together, args=(barrier, self.path, i + 1)) for i in range(n)]
        for p in procs:
            p.start()
        for p in procs:
            p.join(WAIT)
        self.assertEqual([p.exitcode for p in procs], [0] * n)
        self.assertEqual([i["done"] for i in store.load(self.path)], [False] * n)

    def test_remove_deletes_only_that_item(self):
        for title in ("우유 사기", "빨래", "청소"):
            store.add(self.path, title)
        item = store.remove(self.path, 2)
        self.assertEqual(item, {"id": 2, "title": "빨래", "done": False})
        self.assertEqual(
            [(i["id"], i["title"]) for i in store.load(self.path)],
            [(1, "우유 사기"), (3, "청소")],
        )

    def test_remove_last_item_leaves_empty_list(self):
        store.add(self.path, "빨래")
        store.remove(self.path, 1)
        self.assertEqual(store.load(self.path), [])
        self.assertEqual(store.add(self.path, "청소")["id"], 1)

    def test_add_after_remove_does_not_repeat_id(self):
        for title in ("우유 사기", "빨래", "청소"):
            store.add(self.path, title)
        store.remove(self.path, 1)
        self.assertEqual(store.add(self.path, "설거지")["id"], 4)
        self.assertEqual([i["id"] for i in store.load(self.path)], [2, 3, 4])

    def test_remove_unknown_id_changes_nothing(self):
        with self.assertRaises(KeyError):
            store.remove(self.path, 1)
        self.assertFalse(self.path.exists())
        store.add(self.path, "빨래")
        before = self.path.read_bytes()
        for id in (0, -1, 2):
            with self.subTest(id), self.assertRaises(KeyError):
                store.remove(self.path, id)
        self.assertEqual(self.path.read_bytes(), before)

    def test_concurrent_remove_loses_nothing(self):
        n = 10
        for i in range(n + 1):
            store.add(self.path, f"할 일 {i}")
        barrier = CTX.Barrier(n)
        procs = [CTX.Process(target=remove_together, args=(barrier, self.path, i + 1)) for i in range(n)]
        for p in procs:
            p.start()
        for p in procs:
            p.join(WAIT)
        self.assertEqual([p.exitcode for p in procs], [0] * n)
        self.assertEqual([i["id"] for i in store.load(self.path)], [n + 1])
