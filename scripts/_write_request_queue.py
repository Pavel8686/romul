# G:\Romul\scripts\_write_request_queue.py
"""Создаёт scripts/request_queue.py — очередь запросов на данные."""
from pathlib import Path

CONTENT = r'''# G:\Romul\scripts\request_queue.py
"""RequestQueue — очередь запросов на новые данные.

Romul, когда не хватает знаний, генерирует запрос:
"Мне нужно узнать про X".

Статусы: pending → in_progress → resolved / cancelled.

Формат: data/request_queue.jsonl (append-only + update через перезапись).
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


class RequestQueue:
    """Очередь запросов на данные.

    Usage:
        rq = RequestQueue()
        rq.add("Что такое CAPM?", category="finance", priority=5)
        rq.list_pending()
        rq.resolve(req_id, note="Загружено из Bodie Essentials")
        rq.stats()
    """

    STATUSES = ("pending", "in_progress", "resolved", "cancelled")

    def __init__(self, path: str = "data/request_queue.jsonl"):
        self.path = Path(_ROOT) / path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> list[dict]:
        items = []
        if self.path.exists():
            with open(self.path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            items.append(json.loads(line))
                        except Exception:
                            pass
        return items

    def _save_all(self, items: list[dict]) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            for item in items:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")

    def add(self, query: str, category: str = "general",
            priority: int = 3, source: str = "user") -> dict:
        """Добавить запрос (status=pending)."""
        item = {
            "id": f"req_{int(time.time() * 1000)}_{len(self._load()) % 10000}",
            "ts": time.time(),
            "ts_iso": datetime.now().isoformat(timespec="seconds"),
            "query": query,
            "category": category,
            "priority": int(priority),
            "status": "pending",
            "source": source,
            "note": "",
        }
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
        return item

    def list_pending(self, category: Optional[str] = None,
                     limit: int = 50) -> list[dict]:
        items = [x for x in self._load() if x.get("status") == "pending"]
        if category:
            items = [x for x in items if x.get("category") == category]
        items.sort(key=lambda x: (-x.get("priority", 0), x.get("ts", 0)))
        return items[:limit]

    def get(self, req_id: str) -> Optional[dict]:
        for x in self._load():
            if x.get("id") == req_id:
                return x
        return None

    def update(self, req_id: str, **fields) -> bool:
        items = self._load()
        updated = False
        for x in items:
            if x.get("id") == req_id:
                for k, v in fields.items():
                    if k in ("status", "note", "priority", "category"):
                        x[k] = v
                x["updated_ts"] = time.time()
                x["updated_iso"] = datetime.now().isoformat(timespec="seconds")
                updated = True
                break
        if updated:
            self._save_all(items)
        return updated

    def resolve(self, req_id: str, note: str = "") -> bool:
        return self.update(req_id, status="resolved", note=note)

    def cancel(self, req_id: str, note: str = "") -> bool:
        return self.update(req_id, status="cancelled", note=note)

    def stats(self) -> dict:
        items = self._load()
        by_status: dict[str, int] = {}
        by_category: dict[str, int] = {}
        for x in items:
            by_status[x.get("status", "?")] = by_status.get(x.get("status", "?"), 0) + 1
            by_category[x.get("category", "?")] = by_category.get(x.get("category", "?"), 0) + 1
        return {
            "total": len(items),
            "by_status": dict(sorted(by_status.items(), key=lambda kv: -kv[1])),
            "by_category": dict(sorted(by_category.items(), key=lambda kv: -kv[1])),
            "pending": by_status.get("pending", 0),
            "resolved": by_status.get("resolved", 0),
        }

    def clear(self) -> int:
        n = len(self._load())
        if self.path.exists():
            self.path.unlink()
        return n

    def export(self, fmt: str = "json") -> str:
        items = self._load()
        if fmt == "json":
            return json.dumps(items, ensure_ascii=False, indent=2)
        lines = ["# Request Queue", ""]
        for x in items:
            lines.append(f"- **{x['ts_iso']}** [{x['category']}] **{x['query'][:80]}** "
                         f"(priority={x.get('priority', 0)}, status={x['status']})")
            if x.get("note"):
                lines.append(f"  Note: {x['note']}")
        return "\n".join(lines)


if __name__ == "__main__":
    rq = RequestQueue()
    rq.add("Что такое CAPM?", category="finance", priority=5)
    rq.add("Что такое квантовая телепортация?", category="physics", priority=3)
    print("stats:", rq.stats())
    print("\nlist_pending:")
    for x in rq.list_pending():
        print(f"  [{x['category']}] {x['query'][:60]} (p={x['priority']})")
    print("\nexport markdown:")
    print(rq.export(fmt="markdown"))
'''

out = Path(r"G:\Romul\scripts\request_queue.py")
out.write_text(CONTENT, encoding="utf-8")
print(f"written: {out} ({out.stat().st_size} bytes)")