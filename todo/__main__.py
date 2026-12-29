import os
import sys
from datetime import datetime

from todo import store, view

FILE = "todo.json"


def _add(args):
    due = None
    if "--due" in args:
        at = args.index("--due")
        try:
            [text] = args[at + 1:at + 2]
            due = datetime.strptime(text, "%Y-%m-%d").date()
        except ValueError:
            sys.exit('마감일은 연-월-일로 적어 주세요: python3 -m todo add "할 일 제목" --due 2026-12-31')
        args = args[:at] + args[at + 2:]
    title = " ".join(args)
    if not title.strip():
        sys.exit('할 일 제목을 적어 주세요: python3 -m todo add "할 일 제목"')
    store.add(FILE, title, due)


def _change(command, args):
    """번호 하나를 받는 명령(done, undo, remove)을 실행한다."""
    try:
        [text] = args
        id = int(text)
    except ValueError:
        sys.exit(f"할 일 번호를 하나 적어 주세요: python3 -m todo {command} 1")
    try:
        {"done": store.done, "undo": store.undo, "remove": store.remove}[command](FILE, id)
    except KeyError:
        sys.exit(f"{id}번 할 일이 없습니다.")


def main(args):
    if args[:1] == ["add"]:
        _add(args[1:])
    elif args[:1] in (["done"], ["undo"], ["remove"]):
        _change(args[0], args[1:])
    # 파일이나 파이프로 보낼 때는 색 코드가 글자로 섞이지 않게 한다.
    color = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
    print(view.render(store.load(FILE), color=color))


main(sys.argv[1:])
