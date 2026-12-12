"""V4.9b: inbox_watcher.py — MD5 + title (полный патч).
Проблема: 1-й патч применил только _process_file без функций.
Фикс: +_file_hash, +_file_title, +find_new.
Идемпотентно. Бэкап: scripts/inbox_watcher.py.bak.v49b
"""
import shutil
from pathlib import Path

IW = Path("scripts/inbox_watcher.py")
BAK = Path("scripts/inbox_watcher.py.bak.v49b")

# 1. import hashlib (после datetime)
OLD_IMPORT = '''from datetime import datetime
'''
NEW_IMPORT = '''from datetime import datetime
import hashlib  # V4.9b: MD5 для дедупликации
'''

# 2. find_new (старый) — заменить на MD5 + title
OLD_FIND = '''    def find_new(self):
        """Ищет новые файлы в inbox (рекурсивно, включая подпапки)."""
        new_files = []

        for folder_name, folder in [("books", self.books), ("articles", self.articles)]:
            if not folder.exists():
                continue
            # Рекурсивный поиск
            for path in folder.rglob("*"):
                if not path.is_file():
                    continue
'''

NEW_FIND = '''    @staticmethod
    def _file_hash(path):
        """V4.9b: MD5 файла (для дедупликации)."""
        h = hashlib.md5()
        try:
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    h.update(chunk)
        except Exception:
            return None
        return h.hexdigest()

    @staticmethod
    def _file_title(path):
        """V4.9b: title (PDF metadata или имя без расширения)."""
        try:
            from pypdf import PdfReader
            if path.suffix.lower() == ".pdf":
                reader = PdfReader(str(path))
                meta = reader.metadata or {}
                title = meta.get("/Title") or meta.get("Title") or ""
                if title and len(title.strip()) > 3:
                    return title.strip().lower()
        except Exception:
            pass
        stem = path.stem.lower()
        for sep in [" -- ", " - ", " _ "]:
            if sep in stem:
                stem = stem.split(sep)[0]
        return stem.strip()

    def find_new(self):
        """Ищет новые файлы в inbox (рекурсивно, включая подпапки)."""
        new_files = []
        processed_names = set(self.state.get("processed", []))
        processed_hashes = set(self.state.get("processed_hashes", []))
        processed_titles = set(self.state.get("processed_titles", []))

        for folder_name, folder in [("books", self.books), ("articles", self.articles)]:
            if not folder.exists():
                continue
            for path in sorted(folder.rglob("*")):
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
'''

def main():
    if not IW.exists():
        print(f"FAIL: {IW} не найден")
        return 1
    src = IW.read_text(encoding="utf-8")
    applied = []

    if "import hashlib  # V4.9b" not in src:
        if OLD_IMPORT in src:
            src = src.replace(OLD_IMPORT, NEW_IMPORT, 1)
            applied.append("1. import hashlib")
        else:
            applied.append("1. WARN: не нашёл 'from datetime import datetime'")
    else:
        applied.append("1. import hashlib уже есть")

    if "_file_hash" not in src:
        if OLD_FIND in src:
            src = src.replace(OLD_FIND, NEW_FIND, 1)
            applied.append("2. find_new + _file_hash + _file_title")
        else:
            applied.append("2. WARN: не нашёл 'def find_new'")
    else:
        applied.append("2. _file_hash уже есть")

    if 'setdefault("processed_hashes"' not in src:
        # добавить в _process_file, если 3-й патч не применился
        OLD_APPEND = '                    self.state["processed"].append(path.name)\n'
        NEW_APPEND = '''                    self.state["processed"].append(path.name)
                    h = self._file_hash(path)
                    if h:
                        self.state.setdefault("processed_hashes", []).append(h)
                    t = self._file_title(path)
                    if t:
                        self.state.setdefault("processed_titles", []).append(t)
'''
        if OLD_APPEND in src:
            src = src.replace(OLD_APPEND, NEW_APPEND, 1)
            applied.append("3. _process_file: hash + title")
        else:
            applied.append("3. WARN: не нашёл 'self.state[\"processed\"].append'")
    else:
        applied.append("3. hash + title уже есть")

    for a in applied:
        print("  " + a)

    if any("WARN" in a for a in applied):
        print("\n⚠️ Часть патчей не применена.")
        return 2

    if not BAK.exists():
        shutil.copy2(IW, BAK)
        print(f"\nБэкап: {BAK}")

    IW.write_text(src, encoding="utf-8")
    print(f"\nOK: {IW} обновлён (MD5 + title)")
    print("Проверка: python -m py_compile .\\scripts\\inbox_watcher.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())