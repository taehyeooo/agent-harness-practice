import tempfile
import unittest
from pathlib import Path

from todo import store, view


class TodoTest(unittest.TestCase):
    def test_add_and_render(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "t.json"
            store.add(f, "우유 사기")
            self.assertEqual(view.render(store.load(f)), "남은 일 1개\n1 [ ] 우유 사기")
