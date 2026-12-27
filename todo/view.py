"""할 일을 화면에 보여 줄 글로 바꾼다."""


def render(items):
    return "\n".join(f"{i['id']} {'x' if i['done'] else ' '} {i['title']}" for i in items)
