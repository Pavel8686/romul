"""V4.13: inbox_watcher.py — перемещать уже прочитанные книги в read_books/.

Проблема: find_new() пропускает уже прочитанные (⏭), но оставляет PDF в books/.
Фикс: при встрече уже прочитанной книги — перемещаем в data/inbox/read_books/.
"""
from pathlib import Path
import re

PATH = Path("scripts/inbox_watcher.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

# 1. Добавить self.read_books в __init__ (после self.djvu_dir)
OLD_INIT = '''        self.djvu_dir = self.inbox / "djvu"  # V4.10k: DJVU отдельно
        self.djvu_dir.mkdir(parents=True, exist_ok=True)
'''
NEW_INIT = '''        self.djvu_dir = self.inbox / "djvu"  # V4.10k: DJVU отдельно
        self.djvu_dir.mkdir(parents=True, exist_ok=True)
        # V4.13: read_books (уже прочитанные книги)
        self.read_books = self.inbox / "read_books"
        self.read_books.mkdir(parents=True, exist_ok=True)
'''

if "self.read_books" not in src_lf:
    if OLD_INIT not in src_lf:
        print("FAIL: не нашёл self.djvu_dir")
        raise SystemExit(1)
    src_lf = src_lf.replace(OLD_INIT, NEW_INIT, 1)
    print("OK: self.read_books добавлен в __init__")
else:
    print("SKIP: self.read_books уже есть")

# 2. Найти find_new() и заменить логику "уже прочитано" → переместить
m = re.search(r"(    def find_new\([^\)]*\):.*?)(?=\n    def |\n    # =|\Z)", src_lf, re.DOTALL)
if not m:
    print("FAIL: не нашёл find_new")
    raise SystemExit(1)

OLD_FIND = m.group(1)

# Проверим, есть ли уже перемещение
if "read_books" in OLD_FIND:
    print("SKIP: find_new уже перемещает в read_books")
    raise SystemExit(0)

# Ищем паттерн "⏭ Уже прочитано" (или "Уже прочитано")
if "Уже прочитано" not in OLD_FIND:
    print("FAIL: find_new не содержит 'Уже прочитано'")
    print("=== find_new (первые 1500 символов) ===")
    print(OLD_FIND[:1500])
    raise SystemExit(1)

# Заменяем print("⏭ Уже прочитано...") на print + перемещение
# Паттерн: print(f"  ⏭ Уже прочитано (title): {title}") → + перемещение
NEW_FIND = OLD_FIND.replace(
    'print(f"  ⏭ Уже прочитано (title): {title}")',
    '''print(f"  ⏭ Уже прочитано (title): {title}")
                    # V4.13: перемещаем в read_books/
                    try:
                        rel = path.relative_to(self.inbox)
                        dest = self.read_books / rel
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        if dest.exists():
                            dest = dest.with_name(f"{dest.stem}_{int(__import__('time').time())}{dest.suffix}")
                        shutil.move(str(path), str(dest))
                        print(f"  📚 Перемещено в read_books/: {dest.relative_to(self.inbox)}")
                    except Exception as e:
                        print(f"  ⚠️ read_books move error: {e}")''',
    1,
)

# Также заменить для name / hash (если есть)
for marker in [
    'print(f"  ⏭ Уже прочитано (name): {path.name}")',
    'print(f"  ⏭ Уже прочитано (hash): {path.name}")',
]:
    if marker in NEW_FIND:
        NEW_FIND = NEW_FIND.replace(
            marker,
            marker + '''
                    # V4.13: перемещаем в read_books/
                    try:
                        rel = path.relative_to(self.inbox)
                        dest = self.read_books / rel
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        if dest.exists():
                            dest = dest.with_name(f"{dest.stem}_{int(__import__('time').time())}{dest.suffix}")
                        shutil.move(str(path), str(dest))
                        print(f"  📚 Перемещено в read_books/: {dest.relative_to(self.inbox)}")
                    except Exception as e:
                        print(f"  ⚠️ read_books move error: {e}")''',
            1,
        )

src_lf = src_lf.replace(OLD_FIND, NEW_FIND, 1)
PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — find_new перемещает уже прочитанные в read_books/")