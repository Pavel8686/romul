"""V4.10o: inbox_watcher.py — self.crash_dir (если пропал).
Идемпотентно. Бэкап: scripts/inbox_watcher.py.bak.v410o
"""
import shutil
from pathlib import Path

IW = Path("scripts/inbox_watcher.py")
BAK = Path("scripts/inbox_watcher.py.bak.v410o")

OLD = '''        self.djvu_dir = self.inbox / "djvu"  # V4.10k: DJVU отдельно
        self.djvu_dir.mkdir(parents=True, exist_ok=True)'''
NEW = '''        self.djvu_dir = self.inbox / "djvu"  # V4.10k: DJVU отдельно
        self.djvu_dir.mkdir(parents=True, exist_ok=True)
        self.crash_dir = self.inbox / "crash"  # V4.10o: битые книги
        self.crash_dir.mkdir(parents=True, exist_ok=True)'''

def main():
    if not IW.exists():
        print(f"FAIL: {IW} не найден")
        return 1
    src = IW.read_text(encoding="utf-8")
    if "self.crash_dir" in src:
        print("OK: self.crash_dir уже есть")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл self.djvu_dir в __init__")
        print("Пришли: Get-Content .\\scripts\\inbox_watcher.py | Select-Object -Skip 32 -First 10")
        return 2
    if not BAK.exists():
        shutil.copy2(IW, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    IW.write_text(src, encoding="utf-8")
    print(f"OK: {IW} обновлён (self.crash_dir)")
    print("Проверка: python -m py_compile .\\scripts\\inbox_watcher.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())