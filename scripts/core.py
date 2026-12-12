"""
core.py
Блок 8 — Ядро Romul.
Контейнер core. Версия Romul v0.8.

Ядро — неизменяемый модуль. Хранит карту контейнеров,
блоков и связей. Маршрутизирует сигналы. Не обучается.
"""

import json
import os
from pathlib import Path
from datetime import datetime


class Core:
    """Ядро Romul. Аналог таламуса в человеческом мозге."""

    def __init__(self, root="."):
        self.root = Path(root)
        self.identity = {}
        self.core_map = {}
        self.links = {}
        self.loaded = False

    # =========================================================
    # Загрузка / сохранение
    # =========================================================

    def load(self):
        """Загружает identity, core_map, links из файлов."""
        try:
            with open(self.root / "core" / "identity.json", "r", encoding="utf-8") as f:
                self.identity = json.load(f)
            with open(self.root / "core" / "core_map.json", "r", encoding="utf-8") as f:
                self.core_map = json.load(f)
            with open(self.root / "core" / "links.json", "r", encoding="utf-8") as f:
                self.links = json.load(f)
            self.loaded = True
            return True
        except FileNotFoundError as e:
            print(f"Ошибка загрузки: {e}")
            return False
        except json.JSONDecodeError as e:
            print(f"Битый JSON: {e}")
            return False

    def save(self):
        """Сохраняет изменения в файлы."""
        if not self.loaded:
            print("Ядро не загружено. Сначала вызови load().")
            return False

        # Обновляем метаданные
        self.core_map["meta"]["last_updated"] = datetime.now().strftime("%Y-%m-%d")

        with open(self.root / "core" / "core_map.json", "w", encoding="utf-8") as f:
            json.dump(self.core_map, f, ensure_ascii=False, indent=2)
        with open(self.root / "core" / "links.json", "w", encoding="utf-8") as f:
            json.dump(self.links, f, ensure_ascii=False, indent=2)
        return True

    # =========================================================
    # Список / получение
    # =========================================================

    def list_containers(self):
        """Возвращает список всех контейнеров."""
        return list(self.core_map.get("containers", {}).keys())

    def list_blocks(self, container=None):
        """Возвращает список блоков (всех или в конкретном контейнере)."""
        if container:
            c = self.core_map["containers"].get(container, {})
            return list(c.get("blocks", []))
        result = []
        for c in self.core_map["containers"].values():
            result.extend(c.get("blocks", []))
        return result

    def get_block(self, block_id):
        """Возвращает метаданные блока (поиск по всем контейнерам)."""
        for c_name, c in self.core_map["containers"].items():
            if block_id in c.get("blocks", []):
                meta_path = self.root / "containers" / c_name / "blocks" / block_id / "meta.json"
                if meta_path.exists():
                    with open(meta_path, "r", encoding="utf-8") as f:
                        return {"container": c_name, "meta": json.load(f)}
        return None

    def get_links(self, block_id=None):
        """Все связи или связи конкретного блока."""
        all_links = self.links.get("links", [])
        if block_id is None:
            return all_links
        return [l for l in all_links
                if l["source"] == block_id or l["target"] == block_id]

    # =========================================================
    # Регистрация
    # =========================================================

    def register_container(self, name, description):
        """Регистрирует новый контейнер в ядре."""
        if name in self.core_map["containers"]:
            print(f"Контейнер {name} уже зарегистрирован.")
            return False

        self.core_map["containers"][name] = {
            "description": description,
            "blocks": [],
            "registered": datetime.now().strftime("%Y-%m-%d"),
        }
        self.core_map["meta"]["total_containers"] = len(self.core_map["containers"])
        print(f"Контейнер '{name}' зарегистрирован.")
        return True

    def register_block(self, container, block_id):
        """Регистрирует блок в контейнере."""
        if container not in self.core_map["containers"]:
            print(f"Контейнер {container} не существует.")
            return False
        if block_id in self.core_map["containers"][container]["blocks"]:
            print(f"Блок {block_id} уже в контейнере {container}.")
            return False

        self.core_map["containers"][container]["blocks"].append(block_id)
        self.core_map["meta"]["total_blocks"] = len(self.list_blocks())
        print(f"Блок '{block_id}' зарегистрирован в '{container}'.")
        return True

    def add_link(self, source, target, weight=0.5, link_type="excitatory"):
        """Добавляет связь между блоками."""
        # Проверка, что блоки существуют
        if not self._block_exists(source):
            print(f"Источник {source} не найден.")
            return False
        if not self._block_exists(target):
            print(f"Цель {target} не найдена.")
            return False

        link = {
            "source": source,
            "target": target,
            "weight": weight,
            "type": link_type,
            "last_used": datetime.now().strftime("%Y-%m-%d"),
        }
        self.links["links"].append(link)
        self.links["meta"]["total"] = len(self.links["links"])
        self.links["meta"]["last_updated"] = datetime.now().strftime("%Y-%m-%d")
        self.core_map["meta"]["total_links"] = len(self.links["links"])

        key = f"{source} -> {target}"
        self.core_map["links"][key] = {
            "weight": weight,
            "type": link_type,
            "since": datetime.now().strftime("%Y-%m-%d"),
        }
        print(f"Связь добавлена: {key} (weight={weight})")
        return True

    def _block_exists(self, block_id):
        """Проверка, что блок зарегистрирован."""
        return block_id in self.list_blocks()

    # =========================================================
    # Маршрутизация
    # =========================================================

    def route(self, signal_type):
        """
        Простая маршрутизация по типу сигнала.
        В будущем — обучаемая (по весам связей).
        """
        routes = {
            "text":     "language",
            "image":    "reasoning",
            "audio":    "perception",
            "number":   "reasoning",
            "table":    "reasoning",
            "sequence": "language",
        }
        return routes.get(signal_type, "perception")

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Сводка по Romul."""
        return {
            "name":        self.identity.get("name"),
            "version":     self.identity.get("version"),
            "stage":       self.identity.get("stage"),
            "containers":  len(self.core_map.get("containers", {})),
            "blocks":      len(self.list_blocks()),
            "links":       len(self.links.get("links", [])),
            "capabilities": len(self.identity.get("capabilities", [])),
        }

    def __repr__(self):
        s = self.stats()
        return (f"Core(name={s['name']}, v{s['version']}, "
                f"containers={s['containers']}, blocks={s['blocks']}, "
                f"links={s['links']})")


# ============================================================
# Тестирование при прямом запуске
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест ядра Romul")
    print("=" * 60)
    print()

    core = Core()
    if not core.load():
        print("Не удалось загрузить ядро.")
        exit(1)

    print(f"Ядро загружено: {core}")
    print()

    print("Контейнеры:", core.list_containers())
    print()

    for c in core.list_containers():
        blocks = core.list_blocks(c)
        print(f"  {c}: {len(blocks)} блоков")
        for b in blocks:
            print(f"    - {b}")
    print()

    print(f"Всего связей: {len(core.get_links())}")
    print()

    print("Маршрутизация:")
    for sig in ["text", "image", "table", "unknown"]:
        target = core.route(sig)
        print(f"  '{sig}' -> {target}")
    print()

    print("Статистика:", json.dumps(core.stats(), ensure_ascii=False, indent=2))
    print()
    print("=" * 60)
    print("Ядро Romul работает.")
    print("=" * 60)