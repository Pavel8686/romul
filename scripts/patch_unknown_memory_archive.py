"""V3.33.3: патч UnknownMemory.archive_old() — искать в level_*/ (не в корне).
Идемпотентно. Бэкап: scripts/unknown_memory.py.bak.v333
"""
import shutil
from pathlib import Path

UM = Path("scripts/unknown_memory.py")
BAK = Path("scripts/unknown_memory.py.bak.v333")

OLD = '''    def archive_old(self, days=30):
        """Архивирует записи старше N дней, которые так и не разрешились."""
        from datetime import timedelta
        cutoff = datetime.now() - timedelta(days=days)
        archived = 0
        for path in list(self.path.glob("mem_*.json")):
            with open(path, "r", encoding="utf-8") as f:
                r = json.load(f)
            created = datetime.fromisoformat(r["created"])
            if created < cutoff and r["status"] == "pending":
                archive_path = self.path / "archive" / path.name
'''

NEW = '''    def archive_old(self, days=30):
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
                with open(path, "r", encoding="utf-8") as f:
                    r = json.load(f)
                created_str = r.get("created")
                if not created_str:
                    continue
                try:
                    created = datetime.fromisoformat(created_str)
                except Exception:
                    continue
                if created < cutoff and r.get("status") == "pending":
                    archive_path = self.path / "archive" / path.name
'''

# Второй блок: заменить "копирование" на "перемещение"
OLD_ARCHIVE_TAIL = '''                    archive_path = self.path / "archive" / path.name
                    with open(archive_path, "w", encoding="utf-8") as f:
                        json.dump(r, f, ensure_ascii=False, indent=2)
                    path.unlink()
                    archived += 1
        return archived
'''

NEW_ARCHIVE_TAIL = '''                    archive_path = self.path / "archive" / path.name
                    # V3.33.3: перемещаем файл (не копируем), чтобы не оставить дубль
                    try:
                        if archive_path.exists():
                            archive_path.unlink()
                        _shutil.move(str(path), str(archive_path))
                        archived += 1
                    except Exception as e:
                        print(f"  [archive_old] ошибка перемещения {path.name}: {e}")
        return archived
'''

def main():
    if not UM.exists():
        print(f"FAIL: {UM} не найден")
        return 1
    src = UM.read_text(encoding="utf-8")

    if "V3.33.3" in src and "level_1..level_4" in src:
        print("OK: патч V3.33.3 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл начало archive_old (OLD)")
        print("Пришли: Select-String -Path .\\scripts\\unknown_memory.py -Pattern 'def archive_old' -Context 0,20")
        return 2
    if OLD_ARCHIVE_TAIL not in src:
        print("FAIL: не нашёл хвост archive_old (OLD_ARCHIVE_TAIL)")
        print("Пришли: Get-Content .\\scripts\\unknown_memory.py | Select-Object -Skip 127 -First 25")
        return 3

    if not BAK.exists():
        shutil.copy2(UM, BAK)
        print(f"Бэкап: {BAK}")

    src = src.replace(OLD, NEW, 1)
    src = src.replace(OLD_ARCHIVE_TAIL, NEW_ARCHIVE_TAIL, 1)
    UM.write_text(src, encoding="utf-8")
    print(f"OK: {UM} обновлён (V3.33.3: archive_old ищет в level_1..4, move)")
    print("\nПроверка: python -m py_compile .\\scripts\\unknown_memory.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())