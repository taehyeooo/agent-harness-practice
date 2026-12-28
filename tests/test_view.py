import unittest
from datetime import date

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


class DueTest(unittest.TestCase):
    TODAY = date(2026, 12, 28)

    def render(self, due, done=False, color=True):
        items = [{**item(1, "빨래", done), "due": due}]
        return view.render(items, self.TODAY, color).splitlines()[-1]

    def test_overdue_is_red(self):
        self.assertEqual(
            self.render("2026-12-27"),
            "\033[31m1 [ ] 빨래 (마감 2026-12-27, 지남)\033[0m",
        )

    def test_overdue_without_color_is_told_in_words(self):
        self.assertEqual(
            self.render("2026-12-27", color=False), "1 [ ] 빨래 (마감 2026-12-27, 지남)"
        )

    def test_today_and_later_are_not_overdue(self):
        for due in ("2026-12-28", "2026-12-29"):
            with self.subTest(due):
                self.assertEqual(self.render(due), f"1 [ ] 빨래 (마감 {due})")

    def test_done_item_is_not_overdue(self):
        self.assertEqual(self.render("2026-12-27", done=True), "1 [x] 빨래 (마감 2026-12-27)")

    def test_only_overdue_line_is_red(self):
        items = [{**item(1, "빨래"), "due": "2026-12-27"}, item(2, "청소")]
        self.assertEqual(
            view.render(items, self.TODAY, True),
            "남은 일 2개\n\033[31m1 [ ] 빨래 (마감 2026-12-27, 지남)\033[0m\n2 [ ] 청소",
        )
