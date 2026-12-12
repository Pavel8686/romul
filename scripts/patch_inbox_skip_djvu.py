"""V4.10j: inbox_watcher.py — пропускать DJVU в find_new (перенести в djvu/).
Идемпотентно. Бэкап: scripts/inbox_watcher.py.bak.v410j
"""
import shutil
from pathlib import Path

IW = Path("scripts/inbox_watcher.py")
BAK = Path("scripts/inbox_watcher.py.bak.v410j")

# 1. Добавить self.djvu_dir (в __init__)
OLD_INIT = '''        self.processed = self.inbox / "processed"'''
NEW_INIT = '''        self.processed = self.inbox / "processed"
        self.djvu_dir = self.inbox / "djvu"  # V4.10j: DJVU отдельно
        self.djvu_dir.mkdir(parents=True, exist_ok=True)'''

# 2. В find_new: DJVU -> move в djvu/, skip
OLD_FIND = '''            for path in sorted(folder.rglob("*")):
                if not path.is_file():
                    continue
                if path.suffix.lower() not in self.SUPPORTED_EXT:
                    continue
                if path.name in self.state["processed"]:
                    continue
'''
NEW_FIND = '''            for path in sorted(folder.rglob("*")):
                if not path.is_file():
                    continue
                if path.suffix.lower() not in self.SUPPORTED_EXT:
                    continue
                # V4.10j: DJVU -> move в djvu/ (обрабатывать отдельно)
                if path.suffix.lower() == ".djvu":
                    dest = self.djvu_dir / path.name
                    if not dest.exists():
                        try:
                            shutil.move(str(path), str(dest))
                            print(f"  📦 DJVU -> djvu/: {path.name[:60]}")
                        except Exception as e:
                            print(f"  ⚠️ DJVU move error: {e}")
                    continue
                if path.name in self.state["processed"]:
                    continue
'''

def main():
    if not IW.exists():
        print(f"FAIL: {IW} не найден")
        return 1
    src = IW.read_text(encoding="utf-8")
    applied = []

    if "self.djvu_dir" not in src:
        if OLD_INIT in src:
            src = src.replace(OLD_INIT, NEW_INIT, 1)
            applied.append("1. self.djvu_dir")
        else:
            applied.append("1. WARN: не нашёл 'self.processed = self.inbox / \"processed\"'")
    else:
        applied.append("1. self.djvu_dir уже есть")

    if "DJVU -> move" not in src:
        if OLD_FIND in src:
            src = src.replace(OLD_FIND, NEW_FIND, 1)
            applied.append("2. find_new: DJVU -> djvu/")
        else:
            applied.append("2. WARN: не нашёл find_new блок")
    else:
        applied.append("2. DJVU move уже есть")

    for a in applied:
        print("  " + a)

    if any("WARN" in a for a in applied):
        print("\n⚠️ Часть не применена.")
        return 2

    if not BAK.exists():
        shutil.copy2(IW, BAK)
        print(f"\nБэкап: {BAK}")

    IW.write_text(src, encoding="utf-8")
    print(f"\nOK: {IW} обновлён (DJVU -> djvu/)")
    print("Проверка: python -m py_compile .\\scripts\\inbox_watcher.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())