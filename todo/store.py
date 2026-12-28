"""할 일을 JSON 파일에 저장한다."""
import fcntl
import json
import os
import shutil
from contextlib import contextmanager
from pathlib import Path


def load(path):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


@contextmanager
def _locked(folder):
    """폴더를 잠근다. 프로세스가 꺼지면 운영체제가 잠금을 푼다.

    할 일 파일은 저장할 때마다 새 파일로 바뀌어서 잠금 대상으로 쓸 수 없다.
    """
    fd = os.open(folder, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _save(p, items):
    """임시 파일에 다 쓴 뒤 한 번에 바꾼다. 잠근 상태에서만 부른다."""
    if p.exists():
        # os.replace는 읽기 전용 파일도 바꾸므로, 쓸 수 없으면 여기서 PermissionError를 낸다.
        open(p, "r+b").close()
    # 꺼진 프로세스가 남긴 임시 파일은 권한이나 링크를 물려받지 않게 지우고 새로 만든다.
    tmp = p.with_name(f".{p.name}.tmp")
    tmp.unlink(missing_ok=True)
    with open(tmp, "x", encoding="utf-8") as f:
        if p.exists():
            shutil.copymode(p, tmp)
        f.write(json.dumps(items, ensure_ascii=False))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def add(path, title, due=None):
    """할 일을 추가한다. due는 마감일(date)이고, 없으면 파일에 적지 않는다."""
    # 심볼릭 링크면 링크가 아니라 실제 파일을 바꾼다.
    p = Path(path).resolve()
    with _locked(p.parent):
        items = load(p)
        # 지운 할 일이 있으면 개수와 마지막 번호가 다르므로, 가장 큰 번호 다음을 쓴다.
        id = max((i["id"] for i in items), default=0) + 1
        item = {"id": id, "title": title, "done": False}
        if due:
            item["due"] = due.isoformat()
        items.append(item)
        _save(p, items)
    return item


def _find(items, id):
    for item in items:
        if item["id"] == id:
            return item
    raise KeyError(id)


def _mark(path, id, done):
    p = Path(path).resolve()
    with _locked(p.parent):
        items = load(p)
        item = _find(items, id)
        if item["done"] != done:
            item["done"] = done
            _save(p, items)
    return item


def done(path, id):
    """번호가 id인 할 일을 끝냈다고 표시한다. 없는 번호면 KeyError를 낸다."""
    return _mark(path, id, True)


def undo(path, id):
    """번호가 id인 할 일을 남은 일로 되돌린다. 없는 번호면 KeyError를 낸다."""
    return _mark(path, id, False)


def remove(path, id):
    """번호가 id인 할 일을 지우고 돌려준다. 없는 번호면 KeyError를 낸다."""
    p = Path(path).resolve()
    with _locked(p.parent):
        items = load(p)
        item = _find(items, id)
        items.remove(item)
        _save(p, items)
    return item
