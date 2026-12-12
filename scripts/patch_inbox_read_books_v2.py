"""V4.13b: inbox_watcher.py — перемещать уже прочитанные в read_books/ (точные строки).

Патч v1 не сработал: искал '{title}', а в файле '{path.name}'.
Этот патч заменяет БЛОКИ 'Уже прочитано (MD5)' и 'Уже прочитано (title)'
вместе с 'continue' — на перемещение в read_books/.
"""
from pathlib import Path

PATH = Path("scripts/inbox_watcher.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

if "Перемещено в read_books" in src_lf:
    print("SKIP: 'Перемещено в read_books' уже есть")
    raise SystemExit(0)

# Блок 1: MD5
OLD_MD5 = '''                if md5 in processed_hashes:
                    print(f"  ⏭ Уже прочитано (MD5): {path.name}")
                    continue
'''
NEW_MD5 = '''                if md5 in processed_hashes:
                    print(f"  ⏭ Уже прочитано (MD5): {path.name}")
                    # V4.13b: перемещаем в read_books/
                    try:
                        rel = path.relative_to(self.inbox)
                        dest = self.read_books / rel
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        if dest.exists():
                            dest = dest.with_name(f"{dest.stem}_{int(__import__('time').time())}{dest.suffix}")
                        shutil.move(str(path), str(dest))
                        print(f"  📚 Перемещено в read_books/: {rel}")
                    except Exception as e:
                        print(f"  ⚠️ read_books move error: {e}")
                    continue
'''

# Блок 2: title
OLD_TITLE = '''                if t in processed_titles:
                    print(f"  ⏭ Уже прочитано (title): {path.name}")
                    continue
'''
NEW_TITLE = '''                if t in processed_titles:
                    print(f"  ⏭ Уже прочитано (title): {path.name}")
                    # V4.13b: перемещаем в read_books/
                    try:
                        rel = path.relative_to(self.inbox)
                        dest = self.read_books / rel
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        if dest.exists():
                            dest = dest.with_name(f"{dest.stem}_{int(__import__('time').time())}{dest.suffix}")
                        shutil.move(str(path), str(dest))
                        print(f"  📚 Перемещено в read_books/: {rel}")
                    except Exception as e:
                        print(f"  ⚠️ read_books move error: {e}")
                    continue
'''

# Блок 3: name (если есть)
OLD_NAME = '''                if path.name in processed_names:
                    print(f"  ⏭ Уже прочитано (name): {path.name}")
                    continue
'''
NEW_NAME = '''                if path.name in processed_names:
                    print(f"  ⏭ Уже прочитано (name): {path.name}")
                    # V4.13b: перемещаем в read_books/
                    try:
                        rel = path.relative_to(self.inbox)
                        dest = self.read_books / rel
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        if dest.exists():
                            dest = dest.with_name(f"{dest.stem}_{int(__import__('time').time())}{dest.suffix}")
                        shutil.move(str(path), str(dest))
                        print(f"  📚 Перемещено в read_books/: {rel}")
                    except Exception as e:
                        print(f"  ⚠️ read_books move error: {e}")
                    continue
'''

replaced = 0
for OLD, NEW, name in [(OLD_MD5, NEW_MD5, "MD5"), (OLD_TITLE, NEW_TITLE, "title"), (OLD_NAME, NEW_NAME, "name")]:
    if OLD in src_lf:
        src_lf = src_lf.replace(OLD, NEW, 1)
        replaced += 1
        print(f"OK: блок '{name}' заменён")
    else:
        print(f"WARN: блок '{name}' не найден")

if replaced == 0:
    print("FAIL: ни один блок не найден — пришли вывод Select-String")
    raise SystemExit(1)

PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — {replaced} блок(ов) заменено (перемещение в read_books/)")