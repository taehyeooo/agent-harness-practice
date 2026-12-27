"""할 일을 화면에 보여 줄 글로 바꾼다."""

EMPTY = '할 일이 없습니다. 이렇게 추가하세요: python3 -m todo add "할 일 제목"'


def render(items):
    if not items:
        return EMPTY
    width = max(len(str(i["id"])) for i in items)
    left = [i for i in items if not i["done"]]
    done = [i for i in items if i["done"]]
    lines = [f"남은 일 {len(left)}개"]
    lines += [_line(i, width) for i in left]
    if done:
        lines.append(f"끝낸 일 {len(done)}개")
        lines += [_line(i, width) for i in done]
    return "\n".join(lines)


def _line(item, width):
    mark = "x" if item["done"] else " "
    # 제목에 줄바꿈이 있어도 할 일 하나는 한 줄로 보여 준다.
    title = " ".join(item["title"].split())
    return f"{item['id']:>{width}} [{mark}] {title}"
