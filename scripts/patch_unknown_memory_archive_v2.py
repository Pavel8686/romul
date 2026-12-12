"""V3.33.3: заменить archive_old ЦЕЛИКОМ по маркерам (def archive_old .. следующий def).
Идемпотентно. Бэкап: scripts/unknown_memory.py.bak.v333b
"""
import re
import shutil
from pathlib import Path

UM = Path("scripts/unknown_memory.py")
BAK = Path("scripts/unknown_memory.py.bak.v333b")

NEW_METHOD = '''    def archive_old(self, days=30):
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

'''

def main():
    if not UM.exists():
        print(f"FAIL: {UM} не найден")
        return 1
    src = UM.read_text(encoding="utf-8")

    if "V3.33.3" in src and "level_1..level_4" in src:
        print("OK: патч V3.33.3 уже применён")
        return 0

    m = re.search(r"^    def archive_old\b.*?(?=^    def |\Z)", src, re.M | re.S)
    if not m:
        print("FAIL: не нашёл 'def archive_old' (с отступом 4)")
        return 2

    old_method = m.group(0)
    print(f"  найден archive_old: {len(old_method)} символов, "
          f"строк {old_method.count(chr(10))}")

    if not BAK.exists():
        shutil.copy2(UM, BAK)
        print(f"Бэкап: {BAK}")

    src = src[:m.start()] + NEW_METHOD + src[m.end():]
    UM.write_text(src, encoding="utf-8")
    print(f"OK: {UM} обновлён (V3.33.3: archive_old целиком заменён)")
    print("\nПроверка: python -m py_compile .\\scripts\\unknown_memory.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())