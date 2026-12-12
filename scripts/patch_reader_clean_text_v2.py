"""V4.10h: knowledge_reader.py — clean_text → self.clean_text.
Идемпотентно. Бэкап: scripts/knowledge_reader.py.bak.v410h2
"""
import shutil
from pathlib import Path

KR = Path("scripts/knowledge_reader.py")
BAK = Path("scripts/knowledge_reader.py.bak.v410h2")

OLD = '''                    txt = clean_text(txt)'''
NEW = '''                    txt = self.clean_text(txt)'''

def main():
    if not KR.exists():
        print(f"FAIL: {KR} не найден")
        return 1
    src = KR.read_text(encoding="utf-8")
    if "txt = self.clean_text(txt)" in src and "txt = clean_text(txt)" not in src:
        print("OK: self.clean_text уже есть")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'txt = clean_text(txt)'")
        print("Пришли: Get-Content .\\scripts\\knowledge_reader.py | Select-Object -Skip 100 -First 10")
        return 2
    if not BAK.exists():
        shutil.copy2(KR, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    KR.write_text(src, encoding="utf-8")
    print(f"OK: {KR} обновлён (self.clean_text)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())