import sys

from todo import store, view

FILE = "todo.json"


def _change(command, args):
    """번호 하나를 받는 명령(done, remove)을 실행한다."""
    try:
        [text] = args
        id = int(text)
    except ValueError:
        sys.exit(f"할 일 번호를 하나 적어 주세요: python3 -m todo {command} 1")
    try:
        {"done": store.done, "remove": store.remove}[command](FILE, id)
    except KeyError:
        sys.exit(f"{id}번 할 일이 없습니다.")


def main(args):
    if args[:1] == ["add"]:
        store.add(FILE, " ".join(args[1:]))
    elif args[:1] in (["done"], ["remove"]):
        _change(args[0], args[1:])
    print(view.render(store.load(FILE)))


main(sys.argv[1:])
