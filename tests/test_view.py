import unittest

from todo import view


def item(id, title, done=False):
    return {"id": id, "title": title, "done": done}


class RenderTest(unittest.TestCase):
    def test_left_items_come_first_with_count(self):
        items = [item(1, "우유 사기", done=True), item(2, "빨래"), item(3, "청소")]
        self.assertEqual(
            view.render(items),
            "남은 일 2개\n2 [ ] 빨래\n3 [ ] 청소\n끝낸 일 1개\n1 [x] 우유 사기",
        )

    def test_empty_list_tells_how_to_add(self):
        self.assertIn("python3 -m todo add", view.render([]))

    def test_all_done_shows_zero_left(self):
        self.assertEqual(
            view.render([item(1, "빨래", done=True)]),
            "남은 일 0개\n끝낸 일 1개\n1 [x] 빨래",
        )

    def test_newline_title_stays_on_one_line_and_aligned(self):
        items = [item(9, "우유\n사기"), item(10, "빨래\r\n널기"), item(2, "청소", done=True)]
        self.assertEqual(
            view.render(items),
            "남은 일 2개\n 9 [ ] 우유 사기\n10 [ ] 빨래 널기\n끝낸 일 1개\n 2 [x] 청소",
        )
