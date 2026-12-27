"""할 일을 JSON 파일에 저장한다."""
import json
from pathlib import Path


def load(path):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def add(path, title):
    items = load(path)
    item = {"id": len(items) + 1, "title": title, "done": False}
    items.append(item)
    Path(path).write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return item
