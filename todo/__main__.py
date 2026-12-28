import sys

from todo import store, view

FILE = "todo.json"


def _done(args):
    try:
        [text] = args
        id = int(text)
    except ValueError:
        sys.exit("끝낸 할 일의 번호를 하나 적어 주세요: python3 -m todo done 1")
    try:
        store.done(FILE, id)
    except KeyError:
        sys.exit(f"{id}번 할 일이 없습니다.")


def main(args):
    if args[:1] == ["add"]:
        store.add(FILE, " ".join(args[1:]))
    elif args[:1] == ["done"]:
        _done(args[1:])
    print(view.render(store.load(FILE)))


main(sys.argv[1:])
