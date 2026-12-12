"""
unknown_memory.py
B3.5 — Unknown Memory. Контейнер memory.

Хранит записи, которые Romul не смог распознать.
Позволяет возвращаться к ним позже (retrospection).
"""

import json
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))


class UnknownMemory:
    """Память непонятных записей."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.path = self.root / "containers" / "memory" / "unknown"
        self.path.mkdir(parents=True, exist_ok=True)
        (self.path / "archive").mkdir(exist_ok=True)
        self._next_id = self._scan_next_id()

    def _scan_next_id(self):
        """Находит следующий свободный id."""
        max_id = 1999
        for f in self.path.glob("mem_*.json"):
            try:
                num = int(f.stem.replace("mem_", ""))
                if num > max_id:
                    max_id = num
            except ValueError:
                continue
        return max_id + 1

    def add(self, content, source="chat", notes=None):
        """Добавляет запись в unknown."""
        mem_id = f"mem_{self._next_id:04d}"
        self._next_id += 1
        now = datetime.now().isoformat()

        record = {
            "id": mem_id,
            "type": "unknown",
            "content": content,
            "source": source,
            "created": now,
            "last_analyzed": now,
            "retries": 0,
            "force_attempts": 0,
            "hypotheses": [],
            "status": "pending",
            "notes": notes or [],
        }
        # V3.28: писать в level_1 (list_all читает только level_*/)
        level1 = self.path / "level_1"
        level1.mkdir(parents=True, exist_ok=True)
        with open(level1 / f"{mem_id}.json", "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)
        print(f"  [unknown] {mem_id}: {content[:60]}")

        # V4.21.5: добавить в RequestQueue (активное обучение)
        try:
            from scripts.request_queue import RequestQueue
            cat = "general"
            if notes and isinstance(notes, list):
                for n in notes:
                    if isinstance(n, str) and n.startswith("category:"):
                        cat = n.split(":", 1)[1].strip()
                        break
            if content:
                RequestQueue().add(content, category=cat, priority=2, source=f"unknown:{source}")
        except Exception as _e:
            print(f"[UnknownMemory] RequestQueue error: {_e}")


        return record

    def get(self, mem_id):
        for i in range(1, 5):
            path = self.path / f"level_{i}" / f"{mem_id}.json"
            if path.exists():
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        # Fallback: архив
        path = self.path / "archive" / f"{mem_id}.json"
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def list_all(self, status=None):
        records = []
        # Ищем ТОЛЬКО в уровнях (корень игнорируем — там не должно быть файлов)
        for i in range(1, 5):
            subdir = self.path / f"level_{i}"
            if not subdir.exists():
                continue
            for path in sorted(subdir.glob("mem_*.json")):
                with open(path, "r", encoding="utf-8") as f:
                    r = json.load(f)
                if status is None or r.get("status") == status:
                    records.append(r)
        return records

    def update(self, record):
        level = record.get("level", "level_1")
        path = self.path / level / f"{record['id']}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)

    def mark_resolved(self, mem_id, resolution_note):
        """Помечает запись как разрешённую."""
        rec = self.get(mem_id)
        if rec is None:
            return False
        rec["status"] = "resolved"
        rec["notes"].append({
            "timestamp": datetime.now().isoformat(),
            "note": resolution_note,
        })
        self.update(rec)
        return True

    def mark_discard(self, mem_id, reason=""):
        """Помечает запись как мусор."""
        rec = self.get(mem_id)
        if rec is None:
            return False
        rec["status"] = "discard"
        rec["notes"].append({
            "timestamp": datetime.now().isoformat(),
            "note": f"discard: {reason}",
        })
        self.update(rec)
        return True

    def archive_old(self, days=30):
        """Архивирует записи старше N дней, которые так и не разрешились.
        V3.33.3: ищет в level_*/ (не в корне — там файлов нет).
        Перемещает через shutil.move (атомарно на одном диске).
        """
        from datetime import timedelta
        import shutil as _shutil
        cutoff = datetime.now() - timedelta(days=days)
        archived = 0
        # V3.33.3: обходим все уровни level_1..level_4
        for level_i in range(1, 5):
            level_dir = self.path / f"level_{level_i}"
            if not level_dir.exists():
                continue
            for path in sorted(level_dir.glob("mem_*.json")):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        r = json.load(f)
                except Exception:
                    continue
                created_str = r.get("created")
                if not created_str:
                    continue
                try:
                    created = datetime.fromisoformat(created_str)
                except Exception:
                    continue
                if created < cutoff and r.get("status") == "pending":
                    archive_path = self.path / "archive" / path.name
                    try:
                        if archive_path.exists():
                            archive_path.unlink()
                        r["archived_at"] = datetime.now().isoformat()
                        with open(archive_path, "w", encoding="utf-8") as f:
                            json.dump(r, f, ensure_ascii=False, indent=2)
                        # только после успешной записи — удаляем оригинал
                        path.unlink()
                        archived += 1
                    except Exception as e:
                        print(f"  [archive_old] ошибка {path.name}: {e}")
        return archived

    def stats(self):
        result = {"pending": 0, "resolved": 0, "speculative": 0, "discard": 0}
        for r in self.list_all():
            result[r["status"]] = result.get(r["status"], 0) + 1
        result["archive"] = len(list((self.path / "archive").glob("mem_*.json")))
        result["total"] = sum(v for k, v in result.items() if k != "archive")
        return result


if __name__ == "__main__":
    print("=" * 60)
    print("Тест UnknownMemory")
    print("=" * 60)
    print()

    um = UnknownMemory()

    # Тестовые записи
    print("--- Добавление записей ---")
    um.add("version", source="chat", notes=["возможно, опечатка от /version"])
    um.add("ls containers\\interface", source="chat")
    um.add("как дела", source="chat")
    um.add("rsi формула", source="chat")
    print()

    print("--- Список всех ---")
    for r in um.list_all():
        print(f"  [{r['status']}] {r['id']}: {r['content']}")
    print()

    print("--- Статистика ---")
    print(um.stats())
    print()

    print("=" * 60)
    print("UnknownMemory работает.")
    print("=" * 60)