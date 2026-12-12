# G:\Romul\scripts\_write_episodic_memory.py
"""Создаёт scripts/episodic_memory.py — личная история Romul."""
from pathlib import Path

CONTENT = r'''# G:\Romul\scripts\episodic_memory.py
"""Episodic Memory — личная история Romul.

Append-only JSONL лог событий: {ts, event, category, context, outcome}.

События:
- evolve_started / evolve_completed (с category, hypothesis_id, fitness)
- sleep_started / sleep_completed (консолидация)
- adapter_trained (category, loss, samples)
- ask (question, category, confidence)
- learn (category, task)
- error (event, message)

Не заменяет:
- replay_buffer — примеры для few-shot
- knowledge_tree — verified/failed гипотезы
- chat_history — сессия диалога

Это — долговременная память «что я сделал и когда».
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


class EpisodicMemory:
    """Append-only JSONL лог событий Romul.

    Usage:
        ep = EpisodicMemory()
        ep.add("evolve_completed", category="finance",
               context={"hypothesis": "...", "fitness": 0.5},
               outcome="verified")
        ep.recent(n=10)  # последние 10 событий
        ep.by_category("finance", n=20)  # finance-события
        ep.stats()  # {total, by_event, by_category, ...}
    """

    def __init__(self, path: str = "data/episodic_memory.jsonl"):
        self.path = Path(_ROOT) / path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._cache: Optional[list[dict]] = None

    def add(self, event: str, category: str = "general",
            context: Optional[dict] = None, outcome: str = "") -> dict:
        """Добавить событие в личную историю."""
        item = {
            "ts": time.time(),
            "ts_iso": datetime.now().isoformat(timespec="seconds"),
            "event": event,
            "category": category,
            "context": context or {},
            "outcome": outcome,
        }
        try:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"[EpisodicMemory] add error: {e}")
            return item
        # Инвалидация кэша
        self._cache = None
        return item

    def _load(self) -> list[dict]:
        if self._cache is not None:
            return self._cache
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
        self._cache = items
        return items

    def recent(self, n: int = 10) -> list[dict]:
        """Последние N событий (свежие первыми)."""
        items = self._load()
        return list(reversed(items[-n:])) if n > 0 else []

    def by_category(self, category: str, n: int = 20) -> list[dict]:
        """События по категории (свежие первыми)."""
        items = [x for x in self._load() if x.get("category") == category]
        return list(reversed(items[-n:])) if n > 0 else []

    def by_event(self, event: str, n: int = 20) -> list[dict]:
        """События по типу (свежие первыми)."""
        items = [x for x in self._load() if x.get("event") == event]
        return list(reversed(items[-n:])) if n > 0 else []

    def stats(self) -> dict:
        """Статистика: total, by_event, by_category, first_ts, last_ts."""
        items = self._load()
        if not items:
            return {"total": 0, "by_event": {}, "by_category": {},
                    "first_ts": None, "last_ts": None}
        by_event: dict[str, int] = {}
        by_category: dict[str, int] = {}
        for x in items:
            by_event[x.get("event", "?")] = by_event.get(x.get("event", "?"), 0) + 1
            by_category[x.get("category", "?")] = by_category.get(x.get("category", "?"), 0) + 1
        return {
            "total": len(items),
            "by_event": dict(sorted(by_event.items(), key=lambda kv: -kv[1])),
            "by_category": dict(sorted(by_category.items(), key=lambda kv: -kv[1])),
            "first_ts": items[0].get("ts_iso"),
            "last_ts": items[-1].get("ts_iso"),
        }

    def clear(self) -> int:
        """Очистить (вернуть количество удалённых)."""
        n = len(self._load())
        if self.path.exists():
            self.path.unlink()
        self._cache = None
        return n

    def export(self, fmt: str = "json") -> str:
        """Экспорт (json или markdown) — для /history --export."""
        items = self._load()
        if fmt == "json":
            return json.dumps(items, ensure_ascii=False, indent=2)
        lines = ["# Episodic Memory", ""]
        for x in reversed(items):
            lines.append(f"- **{x['ts_iso']}** [{x['category']}] **{x['event']}** "
                         f"{x.get('outcome', '')}")
            if x.get("context"):
                lines.append(f"  ```json\n  {json.dumps(x['context'], ensure_ascii=False)}\n  ```")
        return "\n".join(lines)


if __name__ == "__main__":
    ep = EpisodicMemory()
    ep.add("test_event", category="general",
           context={"msg": "episodic memory smoke"}, outcome="ok")
    print("stats:", ep.stats())
    print("recent:", ep.recent(n=3))
'''

out = Path(r"G:\Romul\scripts\episodic_memory.py")
out.write_text(CONTENT, encoding="utf-8")
print(f"written: {out} ({out.stat().st_size} bytes)")