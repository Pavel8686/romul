"""V4.9: inbox_watcher.py — MD5 + title (дедупликация книг).
Проблема: path.name — дубли с разными именами.
Фикс: MD5 + title в state.
Идемпотентно. Бэкап: scripts/inbox_watcher.py.bak.v49
"""
import shutil
from pathlib import Path

IW = Path("scripts/inbox_watcher.py")
BAK = Path("scripts/inbox_watcher.py.bak.v49")

# 1. Добавить _file_hash и _file_title (перед find_new)
OLD_IMPORTS = '''from consolidator import Consolidator
'''
NEW_IMPORTS = '''from consolidator import Consolidator
import hashlib  # V4.9: MD5 для дедупликации
'''

# 2. Заменить find_new (добавить MD5 + title)
OLD_FIND = '''    def find_new(self):
        """Ищет новые файлы в inbox (рекурсивно, включая подпапки)."""
        new_files = []

        for folder_name, folder in [("books", self.books), ("articles", self.articles)]:
            if not folder.exists():
                continue
            for path in sorted(folder.rglob("*")):
                if path.is_dir():
                    continue
                if path.suffix.lower() not in (".pdf", ".txt", ".md", ".djvu", ".epub"):
                    continue
                if path.name in self.state["processed"]:
                    continue
                new_files.append((folder_name, path))

        return new_files
'''

NEW_FIND = '''    @staticmethod
    def _file_hash(path):
        """V4.9: MD5 файла (для дедупликации)."""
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
        """V4.9: title (PDF metadata или имя без расширения)."""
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
        # fallback: имя без расширения, без длинных хвостов
        stem = path.stem.lower()
        # убрать " -- ..." (Anna's Archive, ISBN и т.п.)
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
                if path.is_dir():
                    continue
                if path.suffix.lower() not in (".pdf", ".txt", ".md", ".djvu", ".epub"):
                    continue
                # 1) по имени
                if path.name in processed_names:
                    continue
                # 2) по MD5
                file_hash = self._file_hash(path)
                if file_hash and file_hash in processed_hashes:
                    print(f"  ⏭ Уже прочитано (MD5): {path.name}")
                    continue
                # 3) по title
                title = self._file_title(path)
                if title and title in processed_titles:
                    print(f"  ⏭ Уже прочитано (title): {path.name}")
                    continue
                new_files.append((folder_name, path))

        return new_files
'''

# 3. В _process_file: сохранить hash + title в state
OLD_APPEND = '''                if result is not None:
                    self.state["processed"].append(path.name)
'''

NEW_APPEND = '''                if result is not None:
                    self.state["processed"].append(path.name)
                    # V4.9: MD5 + title
                    h = self._file_hash(path)
                    if h:
                        self.state.setdefault("processed_hashes", []).append(h)
                    t = self._file_title(path)
                    if t:
                        self.state.setdefault("processed_titles", []).append(t)
'''


def main():
    if not IW.exists():
        print(f"FAIL: {IW} не найден")
        return 1
    src = IW.read_text(encoding="utf-8")

    applied = []

    if "import hashlib  # V4.9" not in src:
        if OLD_IMPORTS in src:
            src = src.replace(OLD_IMPORTS, NEW_IMPORTS, 1)
            applied.append("1. import hashlib")
        else:
            applied.append("1. WARN: не нашёл 'from consolidator import Consolidator'")
    else:
        applied.append("1. import hashlib уже есть")

    if "_file_hash" not in src:
        if OLD_FIND in src:
            src = src.replace(OLD_FIND, NEW_FIND, 1)
            applied.append("2. find_new: MD5 + title")
        else:
            applied.append("2. WARN: не нашёл find_new (OLD)")
    else:
        applied.append("2. MD5 + title уже есть")

    if 'setdefault("processed_hashes"' not in src:
        if OLD_APPEND in src:
            src = src.replace(OLD_APPEND, NEW_APPEND, 1)
            applied.append("3. _process_file: hash + title в state")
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