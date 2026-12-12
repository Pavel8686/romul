"""V4.10o: inbox_watcher.py — path.exists() перед reader.read (дубли).
Идемпотентно. Бэкап: scripts/inbox_watcher.py.bak.v410o2
"""
import shutil
from pathlib import Path

IW = Path("scripts/inbox_watcher.py")
BAK = Path("scripts/inbox_watcher.py.bak.v410o2")

OLD = '''        try:
            # 1. Читаем текст
            text, _ = self.reader.read(path)'''
NEW = '''        try:
            # V4.10o: если файл уже перемещён (дубль) — skip
            if not path.exists():
                print(f"  ⏭ Уже перемещён (дубль): {path.name[:60]}")
                return None
            # 1. Читаем текст
            text, _ = self.reader.read(path)'''

def main():
    if not IW.exists():
        print(f"FAIL: {IW} не найден")
        return 1
    src = IW.read_text(encoding="utf-8")
    if "V4.10o: если файл уже перемещён" in src:
        print("OK: V4.10o уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'text, _ = self.reader.read(path)'")
        print("Пришли: Get-Content .\\scripts\\inbox_watcher.py | Select-Object -Skip 195 -First 10")
        return 2
    if not BAK.exists():
        shutil.copy2(IW, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    IW.write_text(src, encoding="utf-8")
    print(f"OK: {IW} обновлён (path.exists)")
    print("Проверка: python -m py_compile .\\scripts\\inbox_watcher.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())