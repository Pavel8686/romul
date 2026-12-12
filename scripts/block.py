"""
block.py
Блок 9 — Класс Block. Контейнер core. Версия Romul v0.9.

Блок — единица знаний или умения Romul.
"""

import json
from pathlib import Path
from datetime import datetime


VALID_TYPES = {
    "knowledge_block",
    "skill_block",
    "router_block",
    "memory_block",
    "core_block",
}


class Block:
    """Блок Romul — единица знаний или умения."""

    def __init__(self, block_id, container, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.id = block_id
        self.container = container
        self.root = Path(root)
        self.path = self.root / "containers" / container / "blocks" / block_id

        self.type = None
        self.meta = {}
        self.links = {"links": []}
        self.importance = 0.5
        self.created = None

    def create(self, block_type, description, source=None, artifacts=None,
               importance=0.5, extra=None):
        if block_type not in VALID_TYPES:
            raise ValueError(f"Неверный тип: {block_type}. "
                             f"Допустимые: {VALID_TYPES}")

        if self.path.exists():
            print(f"Блок {self.id} уже существует на диске.")
            return False

        self.path.mkdir(parents=True, exist_ok=True)
        self.type = block_type
        self.importance = importance
        self.created = datetime.now().strftime("%Y-%m-%d")

        self.meta = {
            "id": self.id,
            "type": block_type,
            "container": self.container,
            "created": self.created,
            "version": "v0.9",
            "description": description,
            "source": source,
            "artifacts": artifacts or [],
            "importance": importance,
            "links": [],
        }
        if extra:
            self.meta.update(extra)

        self.save()
        print(f"Блок '{self.id}' создан в '{self.container}'.")
        return True

    def load(self):
        meta_path = self.path / "meta.json"
        links_path = self.path / "links.json"

        if not meta_path.exists():
            raise FileNotFoundError(f"Нет meta.json для {self.id}")

        with open(meta_path, "r", encoding="utf-8") as f:
            self.meta = json.load(f)
        if links_path.exists():
            with open(links_path, "r", encoding="utf-8") as f:
                self.links = json.load(f)

        self.type = self.meta.get("type")
        self.importance = self.meta.get("importance", 0.5)
        self.created = self.meta.get("created")
        return True

    def save(self):
        self.path.mkdir(parents=True, exist_ok=True)
        with open(self.path / "meta.json", "w", encoding="utf-8") as f:
            json.dump(self.meta, f, ensure_ascii=False, indent=2)
        with open(self.path / "links.json", "w", encoding="utf-8") as f:
            json.dump(self.links, f, ensure_ascii=False, indent=2)

    def add_link(self, target_block_id, weight=0.5, link_type="excitatory", reason=""):
        link = {
            "source": self.id,
            "target": target_block_id,
            "type": link_type,
            "weight": weight,
            "last_used": datetime.now().strftime("%Y-%m-%d"),
            "reason": reason,
        }
        self.links["links"].append(link)

        if "links" not in self.meta:
            self.meta["links"] = []
        self.meta["links"].append({"to": target_block_id, "reason": reason})

        self.save()
        print(f"Связь добавлена: {self.id} -> {target_block_id} (weight={weight})")
        return True

    def update_importance(self, delta):
        self.importance = max(0.0, min(1.0, self.importance + delta))
        self.meta["importance"] = self.importance
        self.save()
        return self.importance

    def exists(self):
        return self.path.exists()

    def __repr__(self):
        return (f"Block(id={self.id}, type={self.type}, "
                f"container={self.container}, importance={self.importance})")


if __name__ == "__main__":
    print("=" * 60)
    print("Тест класса Block")
    print("=" * 60)
    print()

    print("--- Загрузка существующего блока ---")
    b = Block("block_lm_v1", "language")
    b.load()
    print(b)
    print(f"Связей: {len(b.links['links'])}")
    for link in b.links["links"]:
        print(f"  -> {link['target']} (weight={link['weight']})")
    print()

    print("--- Создание нового блока ---")
    test = Block("block_test_9", "core")
    test.create(
        block_type="skill_block",
        description="Тестовый блок из Блока 9",
        source="scripts/block.py",
        importance=0.3,
        extra={"note": "удалить после теста"},
    )
    print(test)
    print()

    print("Тест прошёл. Удали папку block_test_9 вручную:")
    print("  rmdir /s containers\\core\\blocks\\block_test_9")
    print("=" * 60)