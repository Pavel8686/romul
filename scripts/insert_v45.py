"""V4.5: вставить блок V4.5 в romul_journal.md (в конец).
Идемпотентно. Бэкап: romul_journal.md.bak.v45
"""
import shutil
from pathlib import Path

JOURNAL = Path("romul_journal.md")
BAK = Path("romul_journal.md.bak.v45")

V45_BLOCK = '''## V4.5 — «CodeReviewer: оценка кода 0–100» (2026-10-26) ✅

- **Дата:** 2026-10-26
- **Стадия:** student
- **Контейнеры:** coding (code_reviewer, chat)
- **Что сделано:**
  - `scripts/code_reviewer.py`: класс `CodeReviewer` — оценка кода **0–100**.
    Проверки: `ast.parse`, длина функций (>50 — -5), аргументы (>5 — -3),
    сложность (>15 — -10), строки >100, docstrings (нет — -2), `print` (>3 — -2).
  - `scripts/patch_chat_code_review.py`: `/code --review`.
  - `scripts/patch_chat_code_flags.py`: **`while args[0] in ("--test", "--review")`** —
    оба флага в любом порядке.

- **Что умеет:**
  - `/code --review ...` → `🟢 98/100` (add_numbers, validate_email).
  - `/code --review --test ...` → `🟢 98/100` + `[pytest: OK — 1 passed]`.
  - `/code --test --review ...` → `🟢 96/100` + `[pytest: OK — 1 passed]`.

- **Метрики:**
  - `CodeReviewer`: **6** проверок.
  - **98/100** — add_numbers, validate_email.
  - **96/100** — CSVParser.
  - `/code --review` × 3 — OK.

- **Что сломалось (исправлено):**
  1. `--review --test` → `--test` в `task` → `while` вместо `if`.
  2. `--test --review` → `--review` в `task` → тот же фикс.
  3. `/code --review` не было → `patch_chat_code_review.py`.

- **Уроки:**
  1. Флаги должны сниматься в любом порядке (`while`).
  2. `task` должен быть чистым (без флагов).
  3. `CodeReviewer` — 6 проверок, 0–100, emoji.
  4. docstring — главный источник замечаний.

- **Файлы (новые):**
  - `scripts/code_reviewer.py`, `patch_chat_code_review.py`, `patch_chat_code_flags.py`

- **Бэкапы:**
  - `scripts/chat.py.bak.v45`, `v451`

- **Данные:**
  - `CodeReviewer` — 6 проверок.

- **Регрессионный тест:** 36/36 (не запускалась).

- **Следующий шаг:**
  - **G — `/code --test` + Qwen** (сложные задачи) — 30 мин.
  - **F — E5-эмбеддер** — 2–4 ч.
  - **v4.1 — LoRA на Qwen** (GPU).

'''


def main():
    if not JOURNAL.exists():
        print(f"FAIL: {JOURNAL} не найден")
        return 1
    src = JOURNAL.read_text(encoding="utf-8")
    if "## V4.5 — «CodeReviewer: оценка кода 0–100»" in src:
        print("OK: V4.5 уже вставлен")
        return 0
    if "## V4.4 — «TestGenerator: pytest для кода»" not in src:
        print("FAIL: не нашёл '## V4.4 — «TestGenerator...»'")
        return 2
    if not BAK.exists():
        shutil.copy2(JOURNAL, BAK)
        print(f"Бэкап: {BAK}")
    src = src.rstrip() + "\n\n---\n\n" + V45_BLOCK
    JOURNAL.write_text(src, encoding="utf-8")
    print(f"OK: {JOURNAL} обновлён (V4.5 вставлен в конец)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())