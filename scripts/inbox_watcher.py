"""
inbox_watcher.py
V3.10.1 — InboxWatcher. Контейнер interface. Версия Romul v3.10.

Следит за папкой data/inbox/ и запускает обучение на новых файлах.
"""

import sys
import sys, os
_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _root not in sys.path:
    sys.path.insert(0, _root)
import json
import shutil
from pathlib import Path
from datetime import datetime
import hashlib  # V4.9b: MD5 для дедупликации

sys.path.insert(0, str(Path(__file__).resolve().parent))

from knowledge_reader import KnowledgeReader
from auto_sorter import AutoSorter
from auto_learning import AutoLearningPipeline




def _safe_dest(dest: Path, base: Path) -> Path:
    r"""V4.13i: обход MAX_PATH (\\?\ префикс + сокращение имён > 80)."""
    import sys as _sys
    if len(dest.name) > 80:
        import hashlib as _h
        stem = dest.stem
        hash_part = _h.md5(stem.encode("utf-8", errors="replace")).hexdigest()[:8]
        dest = dest.with_name(f"{stem[:60]}_{hash_part}{dest.suffix}")
    if _sys.platform == "win32":
        return Path("\\\\?\\" + str(dest.resolve()))
    return dest

class InboxWatcher:
    """Следит за папкой inbox и запускает обучение."""

    SUPPORTED_EXT = {".pdf", ".txt", ".md", ".djvu"}

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.inbox = self.root / "data" / "inbox"
        self.books = self.inbox / "books"
        self.articles = self.inbox / "articles"
        self.processed = self.inbox / "processed"
        self.djvu_dir = self.inbox / "djvu"  # V4.10k: DJVU отдельно
        self.djvu_dir.mkdir(parents=True, exist_ok=True)
        # V4.13: read_books (уже прочитанные книги)
        self.read_books = self.inbox / "read_books"
        self.read_books.mkdir(parents=True, exist_ok=True)
        # V4.13h: scans (PDF-картинки, 0 текста — для OCR)
        self.scans = self.inbox / "scans"
        self.scans.mkdir(parents=True, exist_ok=True)
        # V4.12: crash_dir (используется в _process_file, но потерян в __init__)
        self.crash_dir = self.inbox / "crash"
        self.crash_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.inbox / "watcher_state.json"

        # Создаём папки, если нет
        for folder in [self.books, self.articles, self.processed]:
            folder.mkdir(parents=True, exist_ok=True)

        self.reader = KnowledgeReader(self.root)
        self.sorter = AutoSorter(self.root)
        self.pipeline = AutoLearningPipeline(self.root)

        self.state = self._load_state()

    # =========================================================
    # Состояние
    # =========================================================

    def _load_state(self):
        if self.state_file.exists():
            with open(self.state_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"processed": [], "last_scan": None}

    def _save_state(self):
        self.state["last_scan"] = datetime.now().isoformat()
        with open(self.state_file, "w", encoding="utf-8") as f:
            json.dump(self.state, f, ensure_ascii=False, indent=2)

    # =========================================================
    # Поиск новых файлов
    # =========================================================

    @staticmethod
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
                    # V4.13c: перемещаем в read_books/
                    try:
                        rel = path.relative_to(self.inbox)
                        dest = self.read_books / rel
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        if dest.exists():
                            dest = dest.with_name(f"{dest.stem}_{int(__import__('time').time())}{dest.suffix}")
                        shutil.move(str(path), str(_safe_dest(dest, self.read_books)))
                        print(f"  📚 Перемещено в read_books/: {rel}")
                    except Exception as e:
                        print(f"  ⚠️ read_books move error: {e}")
                    continue
                h = self._file_hash(path)
                if h and h in processed_hashes:
                    print(f"  ⏭ Уже прочитано (MD5): {path.name}")
                    # V4.13c: перемещаем в read_books/
                    try:
                        rel = path.relative_to(self.inbox)
                        dest = self.read_books / rel
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        if dest.exists():
                            dest = dest.with_name(f"{dest.stem}_{int(__import__('time').time())}{dest.suffix}")
                        shutil.move(str(path), str(_safe_dest(dest, self.read_books)))
                        print(f"  📚 Перемещено в read_books/: {rel}")
                    except Exception as e:
                        print(f"  ⚠️ read_books move error: {e}")
                    continue
                t = self._file_title(path)
                if t and t in processed_titles:
                    print(f"  ⏭ Уже прочитано (title): {path.name}")
                    # V4.13c: перемещаем в read_books/
                    try:
                        rel = path.relative_to(self.inbox)
                        dest = self.read_books / rel
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        if dest.exists():
                            dest = dest.with_name(f"{dest.stem}_{int(__import__('time').time())}{dest.suffix}")
                        shutil.move(str(path), str(_safe_dest(dest, self.read_books)))
                        print(f"  📚 Перемещено в read_books/: {rel}")
                    except Exception as e:
                        print(f"  ⚠️ read_books move error: {e}")
                    continue
                if path.suffix.lower() not in self.SUPPORTED_EXT:
                    continue
                if path.name in self.state["processed"]:
                    continue
                new_files.append((folder_name, path))

        return new_files

    # =========================================================
    # Обработка
    # =========================================================

    def scan(self, auto_learn=True, limit=None):
        """Сканирует inbox и обрабатывает новые файлы."""
        print("=" * 60)
        print("INBOX WATCHER SCAN")
        print("=" * 60)

        new_files = self.find_new()

        if limit:
            new_files = new_files[:limit]
            print(f"Ограничено до {limit} файлов")

        print(f"Найдено новых файлов: {len(new_files)}")
        print()

        results = []
        for folder_name, path in new_files:
            print(f"--- {folder_name}/{path.name} ---")
            result = self._process_file(folder_name, path)
            self._check_requests(result)
            if result:
                results.append(result)
                # V3.33.3: в state — только если файл реально обработан
                if result is not None:
                    self.state["processed"].append(path.name)
                    h = self._file_hash(path)
                    if h:
                        self.state.setdefault("processed_hashes", []).append(h)
                    t = self._file_title(path)
                    if t:
                        self.state.setdefault("processed_titles", []).append(t)
                # V3.33.3: сохраняем state после каждого файла (атомарность)
                try:
                    self._save_state()
                except Exception as e:
                    print(f"  ⚠️ _save_state error: {e}")
            print()

        # Запуск обучения
        if auto_learn and results:
            print("=" * 60)
            print("ЗАПУСК ОБУЧЕНИЯ НА НОВЫХ ЗНАНИЯХ")
            print("=" * 60)
            try:
                self.pipeline.run_cycle(force=True)
            except Exception as e:
                print(f"Ошибка обучения: {e}")

        return {
            "processed": len(results),
            "files": [r["file"] for r in results if r],
        }

    def _check_requests(self, result):
        """V4.22.4: сравнивать query с СОДЕРЖИМЫМ нового файла."""
        try:
            from scripts.request_queue import RequestQueue
            from scripts.embedder import Embedder
            import numpy as np
            rq = RequestQueue()
            pending = rq.list_pending(limit=20)
            if not pending:
                return
            # Текст нового файла
            file_text = ""
            if isinstance(result, dict):
                file_text = (result.get("text") or "") + " " + (result.get("title") or "")
            if not file_text.strip():
                print("  [RequestQueue] skip: пустой текст файла")
                return
            emb = Embedder(model_key="large")
            v_file = np.array(emb.embed(file_text[:2000]))
            for req in pending:
                try:
                    v_q = np.array(emb.embed(req["query"]))
                    sim = float(np.dot(v_file, v_q) / (np.linalg.norm(v_file) * np.linalg.norm(v_q) + 1e-9))
                    if sim > 0.85:
                        rq.resolve(req["id"], note=f"sim={sim:.2f}")
                        print(f"  [RequestQueue] resolved: {req['id']} ({req['query'][:60]}) sim={sim:.2f}")
                    else:
                        print(f"  [RequestQueue] skip: {req['id']} ({req['query'][:60]}) sim={sim:.2f}")
                except Exception:
                    pass
        except Exception as e:
            print(f"  [RequestQueue] check error: {e}")


    def _process_file(self, folder_name, path):
        """Обрабатывает один файл."""
        try:
            # V4.10o: если файл уже перемещён (дубль) — skip
            if not path.exists():
                print(f"  ⏭ Уже перемещён (дубль): {path.name[:60]}")
                return None
            # 1. Читаем текст
            text, _ = self.reader.read(path)
            if not text or len(text) < 50:
                print(f"  [EMPTY] Файл пустой или слишком короткий")
                # V4.13h3: пустой text (скан) → scans/ (для OCR)
                try:
                    dest = self.scans / path.name
                    if dest.exists():
                        import time as _t
                        dest = self.scans / f"{path.stem}_{int(_t.time())}{path.suffix}"
                    shutil.move(str(path), str(dest))
                    print(f"  [SCAN] Перемещено в scans/: {path.name[:60]}")
                except Exception as e:
                    print(f"  [WARN] scans move error: {e}")
                return None
            # 2. Определяем категорию из пути
            path_lower = str(path).lower()
            if "finance" in path_lower:
                category = "finance"
                method = "path"
            elif "python" in path_lower or "coding" in path_lower:
                category = "coding"
                method = "path"
            elif "medicine" in path_lower:
                category = "medicine"
                method = "path"
            else:
                # Fallback — AutoSorter
                sample = text[:5000]  # больше текста
                classification = self.sorter.classify(sample)
                category = classification["category"]
                method = f"autosorter (conf={classification['confidence']})"

            print(f"  Категория: {category} ({method})")

            # 3. Создаём адаптер
            self.sorter.ensure_adapter(category)

            # 4. Загружаем
            result = self.reader.ingest(
                path,
                topic=category,
                source_name=path.stem,
            )
           
            if result:
                # V4.22.4: читать text ДО shutil.move (файл ещё существует)
                _file_text = ""
                try:
                    if path.suffix.lower() in (".txt", ".md"):
                        _file_text = path.read_text(encoding="utf-8", errors="ignore")[:2000]
                    else:
                        _file_text = str(result.get("text", ""))[:2000]
                except Exception:
                    _file_text = ""
                # 5. Переносим в processed
                dest = self.processed / path.name
                if dest.exists():
                    dest = self.processed / f"{path.stem}_{int(datetime.now().timestamp())}{path.suffix}"
                shutil.move(str(path), str(dest))
                print(f"  ✅ Обработан, перемещён в processed/")
                return {
                    "file": path.name,
                    "category": category,
                    "chunks": result.get("chunks", 0),
                    "moved_to": str(dest.name),
                    "text": _file_text,
                }
            else:
                print(f"  ❌ Ошибка загрузки")
                # V4.13h4: ingest вернул None (chunks 0) → scans/
                try:
                    dest = self.scans / path.name
                    if dest.exists():
                        import time as _t
                        dest = self.scans / f"{path.stem}_{int(_t.time())}{path.suffix}"
                    shutil.move(str(path), str(dest))
                    print(f"  [SCAN] Перемещено в scans/: {path.name[:60]}")
                except Exception as e:
                    print(f"  [WARN] scans move error: {e}")
                return None

        except Exception as e:
            import traceback
            print(traceback.format_exc())
            print(f"  ❌ Ошибка: {e}")
            # V4.10m: битые PDF -> crash/
            try:
                err_name = type(e).__name__
                if "Pdf" in err_name or "pdf" in str(e).lower():
                    dest = self.crash_dir / path.name
                    if dest.exists():
                        import time
                        dest = self.crash_dir / f"{path.stem}_{int(time.time())}{path.suffix}"
                    shutil.move(str(path), str(dest))
                    print(f"  📦 crash: {path.name[:60]}")
            except Exception as me:
                print(f"  ⚠️ crash move error: {me}")
            return None

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Статистика inbox."""
        return {
            "in_books": len(list(self.books.iterdir())) if self.books.exists() else 0,
            "in_articles": len(list(self.articles.iterdir())) if self.articles.exists() else 0,
            "processed_total": len(self.state["processed"]),
            "last_scan": self.state.get("last_scan"),
        }

    def reset_state(self):
        """Сбрасывает состояние (для теста)."""
        self.state = {"processed": [], "last_scan": None}
        self._save_state()
        print("Состояние сброшено.")


if __name__ == "__main__":
    print("=" * 60)
    print("Тест InboxWatcher")
    print("=" * 60)

    watcher = InboxWatcher()

    # 1. Статистика
    print("\n--- 1. Статистика ---")
    print(f"  {watcher.stats()}")

    # 2. Создаём тестовый файл
    print("\n--- 2. Создание тестового файла ---")
    test_file = watcher.articles / "test_article_v310.txt"
    test_content = """
RSI (индекс относительной силы) — это осциллятор, который показывает
перекупленность или перепроданность актива. Значения выше 70 считаются
зоной перекупленности, ниже 30 — зоной перепроданности.

MACD (схождение-расхождение скользящих средних) — трендовый индикатор.
Состоит из двух линий: MACD и сигнальной.

Ключевая ставка ЦБ РФ напрямую влияет на курс рубля. При повышении ставки
рубль обычно укрепляется, при понижении — слабеет.
"""
    test_file.write_text(test_content, encoding="utf-8")
    print(f"  Создан: {test_file}")

    # 3. Сканируем
    print("\n--- 3. Сканирование inbox ---")
    result = watcher.scan(auto_learn=True)

    print("\n--- 4. Результат ---")
    print(f"  {result}")

    # 5. Статистика после
    print("\n--- 5. Статистика после ---")
    print(f"  {watcher.stats()}")

    print()
    print("=" * 60)
    print("InboxWatcher работает.")
    print("=" * 60)
