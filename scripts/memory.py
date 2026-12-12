"""
memory.py
Блок 10 — Класс Memory. Контейнер memory. Версия Romul v0.10.

Память Romul: 4 типа (working, episodic, semantic, procedural).
Хранит содержимое, поддерживает promotion и архивацию.
"""

import json
import math
from pathlib import Path
from datetime import datetime, timedelta


VALID_TYPES = {"working", "episodic", "semantic", "procedural"}

# Веса для формулы важности
IMPORTANCE_WEIGHTS = {
    "recency":      0.3,
    "frequency":    0.3,
    "emotional":    0.2,
    "connectivity": 0.2,
}

# Порог архивации
ARCHIVE_THRESHOLD = 0.2
ARCHIVE_DAYS = 30


class Memory:
    """Память Romul. 4 типа, важность, promotion, архивация."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.path = self.root / "containers" / "memory"
        self._next_id = 1
        self._scan_existing()

    # =========================================================
    # Служебные
    # =========================================================

    def _scan_existing(self):
        """Находит максимальный существующий id, чтобы не пересекаться."""
        for t in VALID_TYPES:
            folder = self.path / t
            if not folder.exists():
                continue
            for f in folder.glob("mem_*.json"):
                try:
                    num = int(f.stem.replace("mem_", ""))
                    if num >= self._next_id:
                        self._next_id = num + 1
                except ValueError:
                    continue

    def _new_id(self):
        mid = f"mem_{self._next_id:04d}"
        self._next_id += 1
        return mid

    def _file_path(self, mem_id, mem_type):
        return self.path / mem_type / f"{mem_id}.json"

    # =========================================================
    # Основные операции
    # =========================================================

    def add(self, content, mem_type="working", source="manual",
            emotional=0.0, tags=None):
        """Добавляет запись в память."""
        if mem_type not in VALID_TYPES:
            raise ValueError(f"Неверный тип памяти: {mem_type}. "
                             f"Допустимые: {VALID_TYPES}")

        mem_id = self._new_id()
        now = datetime.now()

        record = {
            "id": mem_id,
            "type": mem_type,
            "content": content,
            "source": source,
            "created": now.isoformat(),
            "last_used": now.isoformat(),
            "used_count": 0,
            "emotional": float(emotional),
            "connectivity": 0.0,
            "tags": tags or [],
            "importance": 0.5,
        }
        record["importance"] = self._calculate_importance(record)

        folder = self.path / mem_type
        folder.mkdir(parents=True, exist_ok=True)
        with open(self._file_path(mem_id, mem_type), "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)

        print(f"Добавлено [{mem_type}] {mem_id}: {content[:50]}")
        return record

    def get(self, mem_id, mem_type):
        """Загружает одну запись."""
        path = self._file_path(mem_id, mem_type)
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def list_all(self, mem_type):
        """Возвращает все записи заданного типа."""
        folder = self.path / mem_type
        if not folder.exists():
            return []
        records = []
        for path in sorted(folder.glob("mem_*.json")):
            with open(path, "r", encoding="utf-8") as f:
                records.append(json.load(f))
        return records

    def search(self, query, mem_type=None):
        """Поиск по подстроке в content."""
        types = [mem_type] if mem_type else list(VALID_TYPES)
        results = []
        for t in types:
            for rec in self.list_all(t):
                if query.lower() in rec["content"].lower():
                    results.append(rec)
        # Обновляем last_used и used_count для найденных
        for rec in results:
            self._touch(rec)
        return results

    def _touch(self, record):
        """Обновляет last_used и used_count — при использовании."""
        record["last_used"] = datetime.now().isoformat()
        record["used_count"] += 1
        record["importance"] = self._calculate_importance(record)
        path = self._file_path(record["id"], record["type"])
        with open(path, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)

    # =========================================================
    # Формула важности
    # =========================================================

    def _calculate_importance(self, record):
        """importance = 0.3*recency + 0.3*frequency + 0.2*emotional + 0.2*connectivity"""
        # Recency: экспоненциальное затухание, halflife = 7 дней
        last_used = datetime.fromisoformat(record["last_used"])
        days = (datetime.now() - last_used).total_seconds() / 86400
        recency = math.exp(-days / 7.0)

        # Frequency: нормируем used_count в [0, 1] через log
        freq = min(1.0, math.log1p(record["used_count"]) / math.log1p(10))

        # Emotional: [-1, 1] → [0, 1]
        emotional = (record.get("emotional", 0.0) + 1.0) / 2.0

        # Connectivity: уже нормировано (0..1)
        connectivity = record.get("connectivity", 0.0)

        importance = (
            IMPORTANCE_WEIGHTS["recency"]      * recency +
            IMPORTANCE_WEIGHTS["frequency"]    * freq +
            IMPORTANCE_WEIGHTS["emotional"]    * emotional +
            IMPORTANCE_WEIGHTS["connectivity"] * connectivity
        )
        return round(importance, 4)

    # =========================================================
    # Promotion между типами
    # =========================================================

    def promote(self, mem_id, from_type, to_type):
        """Переводит запись из одного типа памяти в другой."""
        if to_type not in VALID_TYPES:
            raise ValueError(f"Неверный целевой тип: {to_type}")

        # Порядок promotion
        order = ["working", "episodic", "semantic", "procedural"]
        if order.index(to_type) <= order.index(from_type):
            print(f"Нельзя понижать: {from_type} → {to_type}")
            return False

        record = self.get(mem_id, from_type)
        if record is None:
            print(f"Запись {mem_id} не найдена в {from_type}.")
            return False

        # Удаляем из старого места
        old_path = self._file_path(mem_id, from_type)
        old_path.unlink()

        # Обновляем и сохраняем в новый тип
        record["type"] = to_type
        record["promoted_from"] = from_type
        record["promoted_at"] = datetime.now().isoformat()
        record["importance"] = self._calculate_importance(record)

        new_path = self._file_path(mem_id, to_type)
        new_path.parent.mkdir(parents=True, exist_ok=True)
        with open(new_path, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)

        print(f"Promoted: {mem_id} ({from_type} → {to_type})")
        return True

    # =========================================================
    # Архивация
    # =========================================================

    def archive_weak(self, dry_run=True):
        """Архивирует записи с importance < ARCHIVE_THRESHOLD и давно неиспользуемые."""
        archived = []
        cutoff = datetime.now() - timedelta(days=ARCHIVE_DAYS)

        for t in VALID_TYPES:
            for rec in self.list_all(t):
                last_used = datetime.fromisoformat(rec["last_used"])
                if (rec["importance"] < ARCHIVE_THRESHOLD
                        and last_used < cutoff):
                    archived.append(rec)
                    if not dry_run:
                        old_path = self._file_path(rec["id"], t)
                        old_path.unlink()
                        rec["archived"] = datetime.now().isoformat()
                        archive_path = self.path / "archive" / f"{rec['id']}.json"
                        with open(archive_path, "w", encoding="utf-8") as f:
                            json.dump(rec, f, ensure_ascii=False, indent=2)

        if dry_run:
            print(f"[DRY RUN] Найдено {len(archived)} записей для архивации.")
        else:
            print(f"Архивировано: {len(archived)} записей.")
        return archived

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Сводка по памяти."""
        result = {}
        total = 0
        for t in VALID_TYPES:
            records = self.list_all(t)
            n = len(records)
            total += n
            avg_importance = (
                round(sum(r["importance"] for r in records) / n, 3)
                if n else 0.0
            )
            result[t] = {"count": n, "avg_importance": avg_importance}

        archive_count = len(list((self.path / "archive").glob("*.json")))
        result["archive"] = {"count": archive_count}
        result["total"] = total
        return result


# ============================================================
# Тестирование при прямом запуске
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест класса Memory")
    print("=" * 60)
    print()

    mem = Memory()

    # 1. Добавляем несколько записей
    print("--- 1. Добавление записей ---")
    mem.add("привет мир", mem_type="working", tags=["greeting"])
    mem.add("я ромул", mem_type="working", tags=["identity"])
    mem.add("нейросеть учится", mem_type="episodic", tags=["learning"])
    mem.add("Париж — столица Франции", mem_type="semantic", tags=["geo"])
    mem.add("как складывать числа", mem_type="procedural", tags=["math"])
    print()

    # 2. Поиск
    print("--- 2. Поиск по 'ромул' ---")
    found = mem.search("ромул")
    for r in found:
        print(f"  [{r['type']}] {r['id']}: {r['content']}")
    print()

    # 3. Promotion
    print("--- 3. Promotion working → episodic ---")
    # Сначала добавим новую запись в working
    rec = mem.add("важное знание", mem_type="working")
    mem.promote(rec["id"], "working", "episodic")
    print()

    # 4. Архивация (dry run)
    print("--- 4. Архивация (dry run) ---")
    mem.archive_weak(dry_run=True)
    print()

    # 5. Статистика
    print("--- 5. Статистика памяти ---")
    stats = mem.stats()
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print()

    print("=" * 60)
    print("Memory работает.")
    print("=" * 60)