"""
container.py
Блок 9 — Класс Container. Контейнер core. Версия Romul v0.9.

Контейнер — группа блоков одной функциональной области.
"""

import json
import sys
from pathlib import Path
from datetime import datetime

# Добавляем папку scripts/ в путь, чтобы найти block.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
from block import Block


class Container:
    """Контейнер Romul — группа блоков."""

    def __init__(self, name, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.name = name
        self.root = Path(root)
        self.path = self.root / "containers" / name
        self.description = ""
        self.blocks = []
        self.registered = None

    def create(self, description):
        if self.path.exists():
            print(f"Контейнер {self.name} уже существует.")
            return False

        self.path.mkdir(parents=True, exist_ok=True)
        (self.path / "blocks").mkdir(exist_ok=True)

        self.description = description
        self.registered = datetime.now().strftime("%Y-%m-%d")
        self.blocks = []

        self._save_config()
        print(f"Контейнер '{self.name}' создан.")
        return True

    def load(self):
        config_path = self.path / "container.json"
        if not config_path.exists():
            raise FileNotFoundError(f"Нет container.json для {self.name}")

        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.description = data.get("description", "")
        self.blocks = data.get("blocks", [])
        self.registered = data.get("created")
        return True

    def _save_config(self):
        config = {
            "name": self.name,
            "description": self.description,
            "created": self.registered or datetime.now().strftime("%Y-%m-%d"),
            "registered_in_core": True,
            "blocks": self.blocks,
        }
        with open(self.path / "container.json", "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

    def save(self):
        self._save_config()

    def create_block(self, block_id, block_type, description,
                     source=None, importance=0.5, extra=None):
        block = Block(block_id, self.name, self.root)
        if not block.create(block_type, description, source=source,
                            importance=importance, extra=extra):
            return None

        if block_id not in self.blocks:
            self.blocks.append(block_id)
            self.save()

        return block

    def get_block(self, block_id):
        if block_id not in self.blocks:
            return None
        block = Block(block_id, self.name, self.root)
        block.load()
        return block

    def list_blocks(self):
        blocks_dir = self.path / "blocks"
        if blocks_dir.exists():
            found = [d.name for d in blocks_dir.iterdir() if d.is_dir()]
            self.blocks = sorted(found)
        return self.blocks

    def count_blocks(self):
        return len(self.list_blocks())

    def exists(self):
        return self.path.exists()

    def __repr__(self):
        return (f"Container(name={self.name}, "
                f"blocks={self.count_blocks()}, "
                f"description='{self.description[:40]}...')")


if __name__ == "__main__":
    print("=" * 60)
    print("Тест класса Container")
    print("=" * 60)
    print()

    for name in ["core", "perception", "reasoning", "language"]:
        c = Container(name)
        c.load()
        print(c)
        for b in c.list_blocks():
            print(f"  - {b}")
        print()

    print("=" * 60)
    print("Container работает.")
    print("=" * 60)