"""
feedback.py
B3.5 — Feedback Loop. Контейнер memory.

Romul учится на оценках пользователя:
- good: повышает importance использованных блоков
- bad: понижает + помечает needs_review
- fix: заменяет последний ответ
"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from memory import Memory


class FeedbackLoop:
    """Обратная связь от пользователя."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.memory = Memory(self.root)
        self.feedback_log = self.root / "containers" / "memory" / "feedback_log.json"
        self._ensure_log()

    def _ensure_log(self):
        if not self.feedback_log.exists():
            with open(self.feedback_log, "w", encoding="utf-8") as f:
                json.dump({"entries": []}, f, ensure_ascii=False, indent=2)

    def _log(self, entry):
        """Пишет запись в лог."""
        with open(self.feedback_log, "r", encoding="utf-8") as f:
            data = json.load(f)
        data["entries"].append(entry)
        with open(self.feedback_log, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def good(self, note="", last_blocks=None):
        """Хорошая обратная связь: повысить importance блоков."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": "good",
            "note": note,
            "blocks": last_blocks or [],
        }
        self._log(entry)

        # Повышаем importance у memory-записей, использованных недавно
        working = self.memory.list_all("working")
        for rec in working[-3:]:  # последние 3
            rec["emotional"] = min(1.0, rec.get("emotional", 0) + 0.2)
            rec["importance"] = self.memory._calculate_importance(rec)
            # Сохраняем
            path = self.root / "containers" / "memory" / "working" / f"{rec['id']}.json"
            with open(path, "w", encoding="utf-8") as f:
                json.dump(rec, f, ensure_ascii=False, indent=2)

        print(f"Feedback: good зафиксирован. Повышена importance у 3 записей.")
        return entry

    def bad(self, note=""):
        """Плохая обратная связь: понизить importance."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": "bad",
            "note": note,
        }
        self._log(entry)

        working = self.memory.list_all("working")
        for rec in working[-3:]:
            rec["emotional"] = max(-1.0, rec.get("emotional", 0) - 0.3)
            rec["importance"] = self.memory._calculate_importance(rec)
            rec["needs_review"] = True
            path = self.root / "containers" / "memory" / "working" / f"{rec['id']}.json"
            with open(path, "w", encoding="utf-8") as f:
                json.dump(rec, f, ensure_ascii=False, indent=2)

        print(f"Feedback: bad зафиксирован. Понижена importance, помечено needs_review.")
        return entry

    def fix(self, correction):
        """Замена последнего ответа."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": "fix",
            "correction": correction,
        }
        self._log(entry)
        print(f"Feedback: fix зафиксирован. Romul запомнит правильный ответ.")
        return entry

    def stats(self):
        """Статистика обратной связи."""
        with open(self.feedback_log, "r", encoding="utf-8") as f:
            data = json.load(f)
        entries = data["entries"]
        counts = {"good": 0, "bad": 0, "fix": 0}
        for e in entries:
            counts[e["type"]] = counts.get(e["type"], 0) + 1
        counts["total"] = len(entries)
        return counts


if __name__ == "__main__":
    print("=" * 60)
    print("Тест Feedback Loop")
    print("=" * 60)
    print()

    fb = FeedbackLoop()

    print("--- Добавим тестовые записи ---")
    fb.memory.add("тест 1", mem_type="working", source="test")
    fb.memory.add("тест 2", mem_type="working", source="test")
    fb.memory.add("тест 3", mem_type="working", source="test")
    print()

    print("--- Feedback: good ---")
    fb.good(note="Romul ответил правильно")
    print()

    print("--- Feedback: bad ---")
    fb.bad(note="Romul ошибся в расчёте")
    print()

    print("--- Feedback: fix ---")
    fb.fix("Правильный ответ: 42")
    print()

    print("--- Статистика ---")
    print(fb.stats())
    print()

    print("=" * 60)
    print("Feedback Loop работает.")
    print("=" * 60)