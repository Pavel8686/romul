"""V4.10k: inbox_watcher.py — self.djvu_dir в __init__ (если нет).
Идемпотентно. Бэкап: scripts/inbox_watcher.py.bak.v410k
"""
import shutil
from pathlib import Path

IW = Path("scripts/inbox_watcher.py")
BAK = Path("scripts/inbox_watcher.py.bak.v410k")

OLD = '''        self.processed = self.inbox / "processed"
        self.state_file = self.inbox / "watcher_state.json"'''

NEW = '''        self.processed = self.inbox / "processed"
        self.djvu_dir = self.inbox / "djvu"  # V4.10k: DJVU отдельно
        self.djvu_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.inbox / "watcher_state.json"'''

def main():
    if not IW.exists():
        print(f"FAIL: {IW} не найден")
        return 1
    src = IW.read_text(encoding="utf-8")
    if "V4.10k: DJVU отдельно" in src and "self.djvu_dir" in src:
        print("OK: V4.10k уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'self.processed = self.inbox / \"processed\"'")
        print("Пришли: Get-Content .\\scripts\\inbox_watcher.py | Select-Object -Skip 33 -First 5")
        return 2
    if not BAK.exists():
        shutil.copy2(IW, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    IW.write_text(src, encoding="utf-8")
    print(f"OK: {IW} обновлён (self.djvu_dir)")
    print("Проверка: python -m py_compile .\\scripts\\inbox_watcher.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())