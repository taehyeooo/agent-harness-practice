"""할 일을 화면에 보여 줄 글로 바꾼다."""
from datetime import date

EMPTY = '할 일이 없습니다. 이렇게 추가하세요: python3 -m todo add "할 일 제목"'
RED = "\033[31m"
RESET = "\033[0m"


def render(items, today=None, color=False):
    """color가 참이면 마감이 지난 남은 일을 빨간색으로 칠한다."""
    if not items:
        return EMPTY
    today = today or date.today()
    width = max(len(str(i["id"])) for i in items)
    left = [i for i in items if not i["done"]]
    done = [i for i in items if i["done"]]
    lines = [f"남은 일 {len(left)}개"]
    lines += [_line(i, width, today, color) for i in left]
    if done:
        lines.append(f"끝낸 일 {len(done)}개")
        lines += [_line(i, width, today, color) for i in done]
    return "\n".join(lines)


def _line(item, width, today, color):
    mark = "x" if item["done"] else " "
    # 제목에 줄바꿈이 있어도 할 일 하나는 한 줄로 보여 준다.
    title = " ".join(item["title"].split())
    line = f"{item['id']:>{width}} [{mark}] {title}"
    due = item.get("due")
    if not due:
        return line
    # 마감일 당일까지는 지난 것이 아니다. 끝낸 일은 늦었는지 따지지 않는다.
    if item["done"] or date.fromisoformat(due) >= today:
        return f"{line} (마감 {due})"
    line = f"{line} (마감 {due}, 지남)"
    return f"{RED}{line}{RESET}" if color else line
