"""
links_manager.py
Блок 11 — LinksManager. Контейнер core.

Управляет всеми связями Romul: загрузка, сохранение,
усиление при использовании, затухание, prune слабых.
"""

import json
import sys
from pathlib import Path
from datetime import datetime

# Импорт Link
sys.path.insert(0, str(Path(__file__).resolve().parent))
from link import Link


class LinksManager:
    """Менеджер связей Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.path = self.root / "core" / "links.json"
        self.links = []

    # =========================================================
    # Загрузка / сохранение
    # =========================================================

    def load(self):
        with open(self.path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.links = [Link.from_dict(l) for l in data.get("links", [])]
        return len(self.links)

    def save(self):
        # Защита от пустого списка
        if not self.links:
            print("⚠️ links пуст — отмена сохранения")
            return False

        data = {
            "links": [l.to_dict() for l in self.links],
            "meta": {
                "total": len(self.links),
                "last_updated": datetime.now().strftime("%Y-%m-%d"),
            },
        }

        # 1. Бэкап
        if self.path.exists():
            backup = self.path.with_suffix(".json.bak")
            try:
                import shutil
                shutil.copy(self.path, backup)
            except Exception as e:
                print(f"⚠️ Бэкап не создан: {e}")

        # 2. Атомарная запись
        temp = self.path.with_suffix(".json.tmp")
        try:
            with open(temp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            temp.replace(self.path)  # атомарная замена
            return True
        except Exception as e:
            print(f"⚠️ Ошибка записи: {e}")
            if temp.exists():
                temp.unlink()
            return False

    # =========================================================
    # Доступ
    # =========================================================

    def find(self, source, target):
        """Находит связь между блоками."""
        for l in self.links:
            if l.source == source and l.target == target:
                return l
        return None

    def get_outgoing(self, source):
        """Исходящие связи блока."""
        return [l for l in self.links if l.source == source]

    def get_incoming(self, target):
        """Входящие связи блока."""
        return [l for l in self.links if l.target == target]

    def get_all(self, block_id):
        """Все связи блока (входящие + исходящие)."""
        return [l for l in self.links
                if l.source == block_id or l.target == block_id]

    # =========================================================
    # Операции
    # =========================================================

    def add(self, source, target, weight=0.5, link_type="excitatory"):
        """Добавляет новую связь (если её нет)."""
        if self.find(source, target):
            print(f"Связь {source} -> {target} уже существует.")
            return None
        link = Link(source, target, weight, link_type)
        self.links.append(link)
        print(f"Связь добавлена: {link.key()} (w={weight})")
        return link

    def strengthen(self, source, target, alpha=0.01):
        """Усиливает связь (или создаёт, если её нет)."""
        l = self.find(source, target)
        if not l:
            l = self.add(source, target)
            return l
        w = l.strengthen(alpha)
        return l

    def decay_all(self, factor=0.99):
        """Затухание всех связей."""
        for l in self.links:
            l.decay(factor)
        return len(self.links)

    def prune_weak(self, threshold=0.1, dry_run=True):
        """Удаляет (или помечает) слабые связи."""
        weak = [l for l in self.links if l.is_weak(threshold)]
        if dry_run:
            print(f"[DRY RUN] Слабых связей: {len(weak)}")
            for l in weak:
                print(f"  {l}")
        else:
            self.links = [l for l in self.links if not l.is_weak(threshold)]
            print(f"Удалено слабых связей: {len(weak)}")
        return weak

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        if not self.links:
            return {"total": 0, "avg_weight": 0.0, "weak": 0}
        weights = [l.weight for l in self.links]
        return {
            "total": len(self.links),
            "avg_weight": round(sum(weights) / len(weights), 3),
            "min_weight": round(min(weights), 3),
            "max_weight": round(max(weights), 3),
            "weak": sum(1 for l in self.links if l.is_weak()),
        }


# ============================================================
# Тестирование при прямом запуске
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест LinksManager")
    print("=" * 60)
    print()

    mgr = LinksManager()
    n = mgr.load()
    print(f"Загружено связей: {n}")
    print()

    print("--- Все связи ---")
    for l in mgr.links:
        print(f"  {l}")
    print()

    print("--- Статистика ---")
    stats = mgr.stats()
    for k, v in stats.items():
        print(f"  {k}: {v}")
    print()

    print("--- Проверка weak (dry run, threshold=0.5) ---")
    mgr.prune_weak(threshold=0.5, dry_run=True)
    print()

    print("=" * 60)
    print("LinksManager работает.")
    print("=" * 60)