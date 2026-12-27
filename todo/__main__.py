import sys

from todo import store, view

FILE = "todo.json"


def main(args):
    if args[:1] == ["add"]:
        store.add(FILE, " ".join(args[1:]))
    print(view.render(store.load(FILE)))


main(sys.argv[1:])
