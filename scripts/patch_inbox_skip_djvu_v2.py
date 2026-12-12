"""V4.10j: inbox_watcher.py — DJVU -> djvu/ (skip в find_new).
Проблема: find_new изменён после MD5 патча.
Фикс: skip DJVU в начале цикла.
Идемпотентно. Бэкап: scripts/inbox_watcher.py.bak.v410j2
"""
import shutil
from pathlib import Path

IW = Path("scripts/inbox_watcher.py")
BAK = Path("scripts/inbox_watcher.py.bak.v410j2")

OLD = '''            for path in sorted(folder.rglob("*")):
                if not path.is_file():
                    continue
                if path.name in processed_names:
                    continue
                h = self._file_hash(path)
                if h and h in processed_hashes:
                    print(f"  ⏭ Уже прочитано (MD5): {path.name}")
                    continue
                t = self._file_title(path)
                if t and t in processed_titles:
                    print(f"  ⏭ Уже прочитано (title): {path.name}")
                    continue
                if path.suffix.lower() not in self.SUPPORTED_EXT:
                    continue
                if path.name in self.state["processed"]:
                    continue
                new_files.append((folder_name, path))
'''

NEW = '''            for path in sorted(folder.rglob("*")):
                if not path.is_file():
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
                if path.name in processed_names:
                    continue
                h = self._file_hash(path)
                if h and h in processed_hashes:
                    print(f"  ⏭ Уже прочитано (MD5): {path.name}")
                    continue
                t = self._file_title(path)
                if t and t in processed_titles:
                    print(f"  ⏭ Уже прочитано (title): {path.name}")
                    continue
                if path.suffix.lower() not in self.SUPPORTED_EXT:
                    continue
                if path.name in self.state["processed"]:
                    continue
                new_files.append((folder_name, path))
'''

def main():
    if not IW.exists():
        print(f"FAIL: {IW} не найден")
        return 1
    src = IW.read_text(encoding="utf-8")
    if "DJVU -> move в djvu/" in src:
        print("OK: V4.10j уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл find_new блок (точный OLD)")
        print("Пришли: Get-Content .\\scripts\\inbox_watcher.py | Select-Object -Skip 100 -First 30")
        return 2
    if not BAK.exists():
        shutil.copy2(IW, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    IW.write_text(src, encoding="utf-8")
    print(f"OK: {IW} обновлён (DJVU -> djvu/)")
    print("Проверка: python -m py_compile .\\scripts\\inbox_watcher.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())