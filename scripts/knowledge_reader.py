"""
knowledge_reader.py
B3 — KnowledgeReader. Контейнер language.

Читает PDF/TXT, разбивает на chunks, загружает в VectorStore,
создаёт knowledge_block для каждого источника.
"""

import sys
import sys, os
_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _root not in sys.path:
    sys.path.insert(0, _root)
import re
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore


# Эвристики классификации
FINANCE_KEYWORDS = {
    "акция", "облигация", "rsi", "macd", "ставка", "инфляция",
    "валют", "рубл", "доллар", "евро", "биржа", "трейд",
    "инвест", "вклад", "депозит", "прибыль", "убыток", "риск",
    "фондов", "котиров", "тренд",
}

CODING_KEYWORDS = {
    "def ", "class ", "import ", "python", "функци", "переменн",
    "список", "словарь", "цикл", "массив", "библиотек", "модул",
    "код", "программ", "компил", "интерпрет", "синтаксис",
}


class KnowledgeReader:
    """Читатель книг и статей для Romul."""

    def __init__(self, root=None, chunk_size=800, chunk_overlap=100):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.vstore = VectorStore(self.root)

        # Папка для книг (если нет — создаём)
        self.books_dir = self.root / "data" / "books"
        self.books_dir.mkdir(parents=True, exist_ok=True)

    # =========================================================
    # Извлечение текста
    # =========================================================

    def read_txt(self, path):
        """Читает TXT-файл."""
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    def read_pdf(self, path):
        """Читает PDF-файл, возвращает текст + список страниц.

        V4.13g2: raise ТОЛЬКО если PdfReader упал (битый PDF).
        Сканы (0 текста) — возвращают ("", []) — _process_file → scans/.
        """
        from pypdf import PdfReader
        try:
            reader = PdfReader(str(path))
        except Exception as e:
            raise RuntimeError(f"PdfReader: {type(e).__name__}: {e}") from e
        pages = []
        full_text = []
        for i, page in enumerate(reader.pages):
            try:
                text = page.extract_text() or ""
                pages.append({"page": i + 1, "text": text})
                full_text.append(text)
            except Exception as e:
                print(f"  Ошибка на стр. {i+1}: {e}")
        return "\n".join(full_text), pages

    def read(self, path):
        """Универсальный метод: определяет формат и читает."""
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Файл не найден: {path}")

        suffix = path.suffix.lower()
        if suffix == ".txt":
            return self.read_txt(path), None
        elif suffix == ".pdf":
            return self.read_pdf(path)
        elif suffix == ".djvu":
            # V4.10e: DJVU → PDF → OCR (Tesseract)
            import subprocess, tempfile
            import pytesseract
            # V4.10g: путь к tesseract.exe + poppler
            pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
            from pdf2image import convert_from_path
            DDJVU = r"C:\Program Files (x86)\DjVuLibre\ddjvu.exe"
            POPPLER = r"C:\Users\Romul\AppData\Local\Microsoft\WinGet\Packages\oschwartz10612.Poppler_Microsoft.Winget.Source_8wekyb3d8bbwe\poppler-25.07.0\Library\bin"
            if not Path(DDJVU).exists():
                DDJVU = "ddjvu"
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
                pdf_path = Path(tf.name)
            try:
                subprocess.run(
                    [DDJVU, "-format=pdf", str(path), str(pdf_path)],
                    check=True, capture_output=True, timeout=1800,
                )
                # OCR PDF (DJVU часто сканы)
                pages = convert_from_path(str(pdf_path), dpi=150, poppler_path=POPPLER)  # V4.10i: 200→150
                all_text = []
                for page in pages:
                    txt = pytesseract.image_to_string(page, lang="rus")  # V4.10i: rus (быстрее)
                    txt = self.clean_text(txt)
                    if txt:
                        all_text.append(txt)
                return "\n".join(all_text), []
            except Exception as e:
                raise NotImplementedError(f"DJVU: {type(e).__name__}: {e}")
            finally:
                try:
                    pdf_path.unlink(missing_ok=True)
                except Exception:
                    pass
        else:
            raise ValueError(f"Неподдерживаемый формат: {suffix}")

    # =========================================================
    # Очистка и разбиение
    # =========================================================

    def clean_text(self, text):
        """Убирает лишние пробелы, переносы, мусор."""
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = "\n".join(line.strip() for line in text.split("\n"))
        text = re.sub(r"[ \t]+", " ", text)
        return text.strip()

    def chunk_text(self, text):
        """
        Разбивает текст на chunks с перекрытием.
        Простая и надёжная логика: фиксированный шаг.
        """
        chunks = []
        step = self.chunk_size - self.chunk_overlap
        if step <= 0:
            raise ValueError("chunk_size должен быть > chunk_overlap")

        start = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunk = text[start:end]

            # Пытаемся закончить на границе предложения
            if end < len(text):
                tail = chunk[-150:]
                match = None
                for m in re.finditer(r"[.!?]\s", tail):
                    match = m
                if match:
                    cut = len(chunk) - len(tail) + match.end()
                    chunk = chunk[:cut]

            # Фильтр: слишком короткие пропускаем
            if len(chunk) > 50:
                chunks.append(chunk.strip())

            # Жёсткий шаг вперёд
            start += step

        return chunks

    # =========================================================
    # Классификация темы
    # =========================================================

    def classify_topic(self, text):
        """Определяет тему по ключевым словам."""
        text_lower = text.lower()
        finance_score = sum(1 for kw in FINANCE_KEYWORDS if kw in text_lower)
        coding_score = sum(1 for kw in CODING_KEYWORDS if kw in text_lower)

        if finance_score > coding_score and finance_score >= 3:
            return "finance"
        elif coding_score > finance_score and coding_score >= 3:
            return "coding"
        else:
            return "general"

    def topic_to_collection(self, topic):
        return {
            "finance": "knowledge_finance",
            "coding": "knowledge_coding",
            "general": "knowledge_general",
        }.get(topic, "knowledge_general")

    # =========================================================
    # Основной метод: читает книгу и загружает в VectorStore
    # =========================================================

    def ingest(self, path, topic=None, source_name=None):
        """
        Читает файл, разбивает на chunks, загружает в VectorStore.
        """
        path = Path(path)
        if source_name is None:
            source_name = path.stem

        print(f"\nЧтение: {path.name}")
        text, pages = self.read(path)
        print(f"  Символов: {len(text)}")
        if pages:
            print(f"  Страниц:  {len(pages)}")

        text = self.clean_text(text)
        print(f"  После очистки: {len(text)}")

        if topic is None:
            topic = self.classify_topic(text)
        print(f"  Тема:    {topic}")

        chunks = self.chunk_text(text)
        print(f"  Chunks:  {len(chunks)}")

        if not chunks:
            print("  ПУСТО — нечего загружать.")
            return None

        collection = self.topic_to_collection(topic)
        now = datetime.now().isoformat()
        metadatas = []
        for i, chunk in enumerate(chunks):
            metadatas.append({
                "source": source_name,
                "topic": topic,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "created": now,
                "file_type": path.suffix.lower(),
            })

        ids = [f"{self._slugify(source_name)}_{i:05d}" for i in range(len(chunks))]

        print(f"  Загрузка в коллекцию '{collection}'...")
        self.vstore.add_documents(
            documents=chunks,
            metadatas=metadatas,
            ids=ids,
            collection=collection,
        )
        print(f"  OK: загружено {len(chunks)} chunks.")

        block_id = f"block_{self._slugify(source_name)}_v1"
        self._create_knowledge_block(block_id, source_name, topic, path, len(chunks))

        return {
            "block_id": block_id,
            "source": source_name,
            "topic": topic,
            "chunks": len(chunks),
            "collection": collection,
            "chars": len(text),
        }

    def _slugify(self, name):
        """Простой слаг для id."""
        s = re.sub(r"[^\w]+", "_", name.lower())
        return s.strip("_")[:30]

    def _create_knowledge_block(self, block_id, source_name, topic, path, n_chunks):
        """Создаёт knowledge_block для источника."""
        block_dir = self.root / "containers" / "language" / "blocks" / block_id
        block_dir.mkdir(parents=True, exist_ok=True)

        meta = {
            "id": block_id,
            "type": "knowledge_block",
            "container": "language",
            "created": datetime.now().strftime("%Y-%m-%d"),
            "version": "v1.1",
            "description": f"Знания из источника: {source_name}",
            "source": str(path.name),
            "topic": topic,
            "chunks": n_chunks,
            "importance": 0.7,
            "links": [],
        }
        with open(block_dir / "meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        with open(block_dir / "links.json", "w", encoding="utf-8") as f:
            json.dump({"links": []}, f, ensure_ascii=False, indent=2)

        print(f"  Создан блок: {block_id}")


# ============================================================
# Тест
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Тест KnowledgeReader")
    print("=" * 60)

    test_file = Path("data/books/test_article.txt")
    test_file.parent.mkdir(parents=True, exist_ok=True)

    if not test_file.exists():
        test_content = """
Технический анализ финансовых рынков.

RSI (индекс относительной силы) — осциллятор, который показывает перекупленность
или перепроданность актива. Значения выше 70 считаются зоной перекупленности,
ниже 30 — зоной перепроданности. RSI рассчитывается на основе средних изменений
цены за период (обычно 14 дней).

MACD (схождение-расхождение скользящих средних) — трендовый индикатор.
Состоит из двух линий: MACD и сигнальной. Пересечение линий даёт сигнал
на покупку или продажу.

Скользящие средние (SMA, EMA) — базовые инструменты технического анализа.
SMA — простое среднее за N периодов. EMA — экспоненциальное, придаёт больший
вес последним ценам. Часто используют комбинации: 50-дневная и 200-дневная.

Ключевая ставка ЦБ РФ напрямую влияет на курс рубля. При повышении ставки
рубль обычно укрепляется, при понижении — слабеет. Также ставка влияет
на доходность вкладов: чем выше ставка, тем выгоднее депозиты.

Инвестирование в облигации — консервативная стратегия. Доходность ниже,
чем у акций, но и риск меньше. Особенно популярны ОФЗ (облигации
федерального займа) — считаются самыми надёжными в России.

Диверсификация портфеля — распределение капитала между разными активами
для снижения риска. Классическая схема: 60% акции, 40% облигации.
        """.strip()
        test_file.write_text(test_content, encoding="utf-8")
        print(f"Создан тестовый файл: {test_file}")

    reader = KnowledgeReader()
    result = reader.ingest(test_file, topic=None)

    print()
    print("=" * 60)
    print("Результат:")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print()
    print("Проверим поиск:")
    for query in ["что такое RSI", "ставка ЦБ", "диверсификация"]:
        results = reader.vstore.search(query, n_results=2,
                                        collection="knowledge_finance")
        print(f"\n  Запрос: {query!r}")
        for r in results:
            print(f"    [{r['distance']:.3f}] {r['document'][:80]}...")

    print()
    print("=" * 60)
    print("KnowledgeReader работает.")
    print("=" * 60)
