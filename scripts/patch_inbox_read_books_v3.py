"""V4.13c: inbox_watcher.py — перемещать уже прочитанные в read_books/.

Патч v2 не сработал: искал `if md5 in processed_hashes:`, а в файле
`if h and h in processed_hashes:`. Этот патч — точные блоки (строки 129-137).
"""
from pathlib import Path

PATH = Path("scripts/inbox_watcher.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

if "Перемещено в read_books" in src_lf:
    print("SKIP: 'Перемещено в read_books' уже есть")
    raise SystemExit(0)

# Точные блоки (как в файле — с `if h and h in` и `if t and t in`)
OLD_MD5 = '''                if h and h in processed_hashes:
                    print(f"  ⏭ Уже прочитано (MD5): {path.name}")
                    continue
'''
NEW_MD5 = '''                if h and h in processed_hashes:
                    print(f"  ⏭ Уже прочитано (MD5): {path.name}")
                    # V4.13c: перемещаем в read_books/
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

OLD_TITLE = '''                if t and t in processed_titles:
                    print(f"  ⏭ Уже прочитано (title): {path.name}")
                    continue
'''
NEW_TITLE = '''                if t and t in processed_titles:
                    print(f"  ⏭ Уже прочитано (title): {path.name}")
                    # V4.13c: перемещаем в read_books/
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

# name — без print, просто continue
OLD_NAME = '''                if path.name in processed_names:
                    continue
'''
NEW_NAME = '''                if path.name in processed_names:
                    # V4.13c: перемещаем в read_books/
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
    print("FAIL: ни один блок не найден")
    raise SystemExit(1)

PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — {replaced} блок(ов) заменено")