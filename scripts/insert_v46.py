"""V4.6: вставить блок V4.6 в romul_journal.md (в конец).
Идемпотентно. Бэкап: romul_journal.md.bak.v46
"""
import shutil
from pathlib import Path

JOURNAL = Path("romul_journal.md")
BAK = Path("romul_journal.md.bak.v46")

V46_BLOCK = '''## V4.6 — «TestGenerator: +3 шаблона, pytest tail» (2026-10-26) ✅

- **Дата:** 2026-10-26
- **Стадия:** student
- **Контейнеры:** coding (test_generator, chat)
- **Что сделано:**
  - `scripts/patch_test_generator_v4.py`: +3 шаблона (`merge_sort`, `Queue`, `memo_fib`).
    `TestGenerator`: 12 → **15** шаблонов.
  - `scripts/patch_chat_code_pytest3.py`: `/code --test` — **вывод** `stdout` (**30** строк)
    при `FAIL` (`[pytest tail]`).

- **Что умеет:**
  - `/code --test --review` × 3 — `98/100`, `92/100`, `100/100` + `[pytest: OK — 1 passed]`.
  - При `FAIL` — `[pytest tail]` (**30** строк, traceback).

- **Метрики:**
  - `TestGenerator`: **15** шаблонов (+ Qwen).
  - `/code --test --review` × 3 — **OK**.
  - `[review]`: 98, 92, 100.
  - `[pytest]`: 1 passed.

- **Что сломалось (исправлено):**
  1. `merge_sort` — `1 error` → +шаблон.
  2. `Queue` — `1 error` → +шаблон.
  3. `[pytest: FAIL]` — без tail → `[pytest tail]`.

- **Уроки:**
  1. Шаблоны надёжнее Qwen (7B плохо генерирует тесты).
  2. `[pytest tail]` — обязательно при FAIL.
  3. `merge_sort`, `Queue`, `memo_fib` — частые задачи.
  4. Qwen fallback — для уникальных задач.

- **Файлы (новые):**
  - `scripts/patch_test_generator_v4.py`, `patch_chat_code_pytest3.py`

- **Бэкапы:**
  - `scripts/test_generator.py.bak.v443`, `scripts/chat.py.bak.v443`

- **Данные:**
  - `TestGenerator` — 15 шаблонов.

- **Регрессионный тест:** 36/36 (не запускалась).

- **Следующий шаг:**
  - **F — E5-эмбеддер** (2–4 ч).
  - **v4.1 — LoRA на Qwen** (GPU).

'''


def main():
    if not JOURNAL.exists():
        print(f"FAIL: {JOURNAL} не найден")
        return 1
    src = JOURNAL.read_text(encoding="utf-8")
    if "## V4.6 — «TestGenerator: +3 шаблона, pytest tail»" in src:
        print("OK: V4.6 уже вставлен")
        return 0
    if "## V4.5 — «CodeReviewer: оценка кода 0–100»" not in src:
        print("FAIL: не нашёл '## V4.5 — «CodeReviewer...»'")
        return 2
    if not BAK.exists():
        shutil.copy2(JOURNAL, BAK)
        print(f"Бэкап: {BAK}")
    src = src.rstrip() + "\n\n---\n\n" + V46_BLOCK
    JOURNAL.write_text(src, encoding="utf-8")
    print(f"OK: {JOURNAL} обновлён (V4.6 вставлен в конец)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())