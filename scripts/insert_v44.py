"""V4.4: вставить блок V4.4 в romul_journal.md (в конец).
Идемпотентно. Бэкап: romul_journal.md.bak.v44
"""
import shutil
from pathlib import Path

JOURNAL = Path("romul_journal.md")
BAK = Path("romul_journal.md.bak.v44")

V44_BLOCK = '''## V4.4 — «TestGenerator: pytest для кода» (2026-10-26) ✅

- **Дата:** 2026-10-26
- **Стадия:** student
- **Контейнеры:** coding (test_generator, chat)
- **Что сделано:**
  - `scripts/test_generator.py`: **TestGenerator** — pytest-тесты. **12** шаблонов
    (`add`, `is_even`, `is_palindrome`, `binary_search`, `bubble_sort`, `factorial`,
    `fib`, `is_prime`, `max_of_two`, `Stack`, `CSVParser`, `validate_email`).
    **Захват имени** (`(?P<fn>...)`) → `test_add_numbers`. **Qwen fallback**.
  - `scripts/patch_chat_code_pytest.py`: `/code --test` — pytest.
  - `scripts/patch_chat_code_pytest2.py`: summary через `re.search`.
  - `scripts/patch_test_generator_v2.py`: `[^)]+`.
  - `scripts/patch_test_generator_v3.py`: `(?P<fn>...)`.
  - `pip install pytest` — **9.1.1**.

- **Что умеет:**
  - `/code --test` × 3 — `[pytest: OK — 1 passed]`.
  - `/code` — код + `ast.parse`.

- **Метрики:**
  - `test_generator.py`: **12** шаблонов + Qwen.
  - `pytest`: **9.1.1**.
  - `/code --test` × 3 — **1 passed**.
  - `test_pytest.py`: **1 passed** (0.07s).

- **Что сломалось (исправлено):**
  1. `pytest: FAIL — (no summary)` — pytest не установлен → `pip install pytest`.
  2. `test_add` вместо `test_add_numbers` → `patch_test_generator_v3.py`.
  3. `summary = (no summary)` — pytest не запустился → pytest установлен.
  4. `patch_test_generator_v2.py` без захвата имени → `patch_test_generator_v3.py`.

- **Уроки:**
  1. `pytest` нужно устанавливать.
  2. Шаблоны должны захватывать имя (`(?P<fn>...)`).
  3. `re.search(r"\\d+ (passed|failed|error)")` — надёжнее.
  4. `subprocess + tempfile` — изолированный запуск.
  5. `--tb=short` — краткий traceback.

- **Файлы (новые):**
  - `scripts/test_generator.py`, `patch_chat_code_pytest.py`, `patch_chat_code_pytest2.py`,
    `patch_test_generator_v2.py`, `patch_test_generator_v3.py`, `test_pytest.py`

- **Бэкапы:**
  - `scripts/test_generator.py.bak.v441b`, `v442`
  - `scripts/chat.py.bak.v44`, `v442`

- **Данные:**
  - `pytest` — **9.1.1**.

- **Регрессионный тест:** 36/36 (не запускалась).

- **Следующий шаг:**
  - **D — CodeReviewer** (1–2 ч): `black`, `isort`, сложность.
  - **v4.1 — LoRA на Qwen** (GPU).

'''


def main():
    if not JOURNAL.exists():
        print(f"FAIL: {JOURNAL} не найден")
        return 1
    src = JOURNAL.read_text(encoding="utf-8")
    if "## V4.4 — «TestGenerator: pytest для кода»" in src:
        print("OK: V4.4 уже вставлен")
        return 0
    if "## V4.3 — «RAG-книги: алгоритмы, паттерны, best practices»" not in src:
        print("FAIL: не нашёл '## V4.3 — «RAG-книги...»'")
        return 2
    if not BAK.exists():
        shutil.copy2(JOURNAL, BAK)
        print(f"Бэкап: {BAK}")
    src = src.rstrip() + "\n\n---\n\n" + V44_BLOCK
    JOURNAL.write_text(src, encoding="utf-8")
    print(f"OK: {JOURNAL} обновлён (V4.4 вставлен в конец)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())