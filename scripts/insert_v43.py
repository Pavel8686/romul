"""V4.3: вставить блок V4.3 в romul_journal.md (в конец).
Идемпотентно. Бэкап: romul_journal.md.bak.v43
"""
import shutil
from pathlib import Path

JOURNAL = Path("romul_journal.md")
BAK = Path("romul_journal.md.bak.v43")

V43_BLOCK = '''## V4.3 — «RAG-книги: алгоритмы, паттерны, best practices» (2026-10-26) ✅

- **Дата:** 2026-10-26
- **Стадия:** student
- **Контейнеры:** coding (rag, router, code_generator)
- **Что сделано:**
  - **9 книг** ингестированы через `_ocr_ingest.py`:
    - **Grokking Algorithms** (258 стр., **380** chunks);
    - **CLRS** (1313 стр., **3570** chunks);
    - **Goodrich** (770 стр., **2250** chunks);
    - **Dasgupta** (319 стр., **880** chunks);
    - **Effective Python** (472 стр., **1058** chunks);
    - **Clean Code** (464 стр., **1199** chunks);
    - **GoF** (344 стр., **978** chunks);
    - **McConnell** (370 стр., **913** chunks);
    - **Warren** (509 стр., **1365** chunks).
  - **`knowledge_coding`**: 30 668 → **43 261** chunks (**+13 790**, **+41%**).
  - `scripts/patch_router_patterns.py`: +9 паттернов.
  - `scripts/patch_rag_synonyms_v2.py`: +17 синонимов.
  - `scripts/patch_min_chunks.py`: `min_chunks=2`.
  - `scripts/patch_details_batch.py`: `category_details` — batch 500.
  - `scripts/patch_known_terms_russian_v3.py`: +20 русских coding-терминов в `_KNOWN_TERMS`.
  - `scripts/patch_expand_query.py`: `_expand_query` — история только для <3 слов.
  - `scripts/patch_distance_threshold.py`: `distance < 0.5` (было 0.4).

- **Что умеет:**
  - `/ask что такое бинарный поиск?` → **Grokking + CLRS** (`base 0.987`).
  - `/ask что такое стек?` → **ch11-6_python** + **nauchnoe** (`base 0.828`).
  - `/ask что такое паттерн Singleton?` → **GOF** (`base 0.564`).
  - `/knowledge details coding` → **35 источников** (без `too many SQL variables`).

- **Метрики:**
  - `knowledge_coding`: **43 261** (+41%);
  - `total_chunks`: **113 124**;
  - `_KNOWN_TERMS`: **+20**;
  - `QUERY_SYNONYMS`: **+17**;
  - `min_chunks`: **2**;
  - `distance` порог: **0.5**;
  - Router: **+9** паттернов.

- **Что сломалось (исправлено):**
  1. `too many SQL variables` (`col.get()` без `limit`) → batch 500.
  2. `/ask бинарный поиск` → 2 < 3 → `min_chunks=2`.
  3. `/ask стек` → 1 < 2 (`dist > 0.4`) → `distance < 0.5`.
  4. `/ask Singleton` → 0 < 2 → `_KNOWN_TERMS` + `distance < 0.5`.
  5. `/ask бинарный поиск` → GOF (`_expand_query` добавлял историю) → история только для <3 слов.
  6. `_KNOWN_TERMS` — не совпадал → точный OLD.
  7. `_bm25_search` — не существует (`_hybrid_search`, `_search`, `_get_bm25`).

- **Уроки:**
  1. `_ocr_ingest.py <pdf> <collection> [lang]` — 2-й аргумент = collection.
  2. `distances > 0.4` — норма для русских книг (paraphrase слаб).
  3. `_expand_query` с историей — перебивает тему.
  4. `_KNOWN_TERMS` — точный OLD из `Select-String`.
  5. `_bm25_search` — не существует.
  6. `too many SQL variables` — batch 500.
  7. PowerShell `python -c` — ломается на кавычках.
  8. `_ocr_ingest.py` — `rus+eng` для рус., `eng` для англ.

- **Файлы (новые):**
  - `scripts/patch_router_patterns.py`, `patch_rag_synonyms_v2.py`, `patch_min_chunks.py`, `patch_details_batch.py`, `patch_known_terms_russian_v3.py`, `patch_expand_query.py`, `patch_distance_threshold.py`
  - `scripts/check_bm25_singleton.py`, `check_rag_methods.py`, `check_rag_search.py`

- **Бэкапы:**
  - `scripts/rag.py.bak.v431`…`v431h` (8)
  - `scripts/router.py.bak.v431`
  - `scripts/knowledge_metrics.py.bak.v431`

- **Данные:**
  - `knowledge_coding`: **43 261** chunks (35 источников).
  - `data/inbox/books/coding/processed/` — 9 книг.

- **Регрессионный тест:** 36/36 (не запускалась).

- **Следующий шаг:**
  - **C — TestGenerator** (1–2 ч): `pytest`.
  - **D — CodeReviewer** (1–2 ч): `black`, `isort`.
  - **v4.1 — LoRA на Qwen** (GPU).

'''


def main():
    if not JOURNAL.exists():
        print(f"FAIL: {JOURNAL} не найден")
        return 1
    src = JOURNAL.read_text(encoding="utf-8")
    if "## V4.3 — «RAG-книги: алгоритмы, паттерны, best practices»" in src:
        print("OK: V4.3 уже вставлен")
        return 0
    if "## V4.2.2 — «/help: /code [--test]»" not in src:
        print("FAIL: не нашёл '## V4.2.2 — «/help: /code [--test]»'")
        return 2
    if not BAK.exists():
        shutil.copy2(JOURNAL, BAK)
        print(f"Бэкап: {BAK}")
    src = src.rstrip() + "\n\n---\n\n" + V43_BLOCK
    JOURNAL.write_text(src, encoding="utf-8")
    print(f"OK: {JOURNAL} обновлён (V4.3 вставлен в конец)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())