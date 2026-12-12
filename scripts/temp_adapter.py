"""Temp Adapter — временный адаптер для новой области.

На CPU: нельзя обучать LoRA через Ollama.
Поэтому temp adapter = сбор примеров + few-shot в промте.
На GPU (потом): заменить на реальный LoRA (peft) с EWC.
"""
import json
import time
from pathlib import Path


class TempAdapter:
    def __init__(self, category, root="data/temp_adapters"):
        self.category = category
        self.dir = Path(root)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / f"{category}_{int(time.time())}.jsonl"
        self.items = []

    def add(self, task, answer):
        item = {"task": task, "answer": answer, "ts": time.time()}
        self.items.append(item)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    def as_few_shot(self, n=2):
        """Возвращает n последних примеров как few-shot."""
        return self.items[-n:]

    def size(self):
        return len(self.items)

    def consolidate_to(self, replay_buffer):
        """Переносит всё в replay_buffer (постоянная память)."""
        added = 0
        for item in self.items:
            replay_buffer.add({
                "task": item["task"],
                "code": item["answer"],
                "category": self.category,
                "timestamp": item["ts"],
            })
            added += 1
        return added

    def delete(self):
        if self.path.exists():
            self.path.unlink()


if __name__ == "__main__":
    ta = TempAdapter("coding")
    ta.add("test task", "def f(): pass")
    print("size:", ta.size())
    print("few_shot:", ta.as_few_shot(1))
    ta.delete()
    print("OK")