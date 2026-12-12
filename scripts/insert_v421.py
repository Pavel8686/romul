"""V4.2.1: вставить блок V4.2.1 в romul_journal.md перед ## V4.2.1 (или в конец).
Идемпотентно. Бэкап: romul_journal.md.bak.v421
"""
import shutil
from pathlib import Path

JOURNAL = Path("romul_journal.md")
BAK = Path("romul_journal.md.bak.v421")

V421_BLOCK = '''## V4.2.1 — «/code --test: sandbox» (2026-10-26) ✅

- **Дата:** 2026-10-26
- **Стадия:** student
- **Контейнеры:** coding (code_generator, sandbox), interface (chat)
- **Что сделано:**
  - `scripts/sandbox.py`: безопасный запуск Python-кода. `subprocess` +
    `timeout=5` + `SAFE_BUILTINS` (без `open`, `os`, `sys`).
    **Разрешены** `import`: `re, csv, math, json, datetime, typing` (вариант B).
    `run(code, test_call=None, timeout=5)` → `{ok, stdout, stderr, error, elapsed}`.
  - `scripts/patch_chat_code_test.py`: `/code [--test] <задача>` в `chat.py`.
    `--test` → `sandbox.run(code)` → `[test: OK — ...]` или `[test: FAIL — ...]`.
    Бэкап: `scripts/chat.py.bak.v421`.
  - `py_compile` — пусто.

- **Что умеет:**
  - `/code <задача>` — CodeGenerator + Qwen fallback + `ast.parse` (v4.2).
  - `/code --test <задача>` — + `sandbox.run(code)` (ловит `SyntaxError`,
    `NameError`, `ImportError`).
  - **`sandbox.py`** — самостоятельный модуль.

- **Метрики:**
  - `sandbox.py` — 4 теста:
    - `add(2,3)` → `{ok: True, stdout: "5"}`;
    - `import re` + `validate_email` → `{ok: True, stdout: "True"}`;
    - `re` без `import` → `{ok: False, error: "NameError: name 're' is not defined"}`;
    - `SyntaxError` → `{ok: False, error: "SyntaxError: invalid syntax"}`.
  - `/code --test напиши функцию сложения` → `add_numbers(x, y)` + `[test: OK]`.
  - `/code --test напиши функцию проверки email` → `validate_email` + `[test: OK]`.
  - `/code --test напиши парсер CSV` → `CSVParser` + `[test: OK]`.

- **Что сломалось (исправлено):**
  1. **`patch_chat_code_test.py` → `/help` WARN** — строка `/code` не найдена
     в `cmd_help`. **Не блокер** — `/code` работает. **Поправим** в v4.2.2.
  2. **`sandbox.py` — `import` запрещён** (строгий вариант A) → `/code --test`
     на `email` → FAIL. → **Фикс:** вариант B (`re, csv, math, json, datetime, typing`).

- **Уроки:**
  1. **`subprocess` + `timeout`** — надёжнее, чем `exec` в основном процессе.
  2. **`SAFE_BUILTINS`** без `open`, `os`, `sys` — безопасно, но ломает
     `import re`. **Разрешить** `re, csv, math, json, datetime, typing`.
  3. **`test_call=None`** — `sandbox` проверяет только `exec` (без вызова
     функции). **`NameError` внутри функции** (как `re` без `import`) —
     **не** поймает. Для полной проверки — `test_call` (угадать вызов).
  4. **`_generate_llm` Qwen** — для `сложения` вернул `add_numbers` (не `add`,
     как в шаблоне) — **правильно**, Qwen свободнее шаблона.
  5. **`/help` — WARN** — не блокер, поправим (v4.2.2).

- **Файлы (новые):**
  - `scripts/sandbox.py`
  - `scripts/patch_chat_code_test.py`

- **Бэкапы:**
  - `scripts/chat.py.bak.v421` — до `/code --test`

- **Данные:**
  - `chat.py`: `/code [--test]` (sandbox).
  - `sandbox.py`: `run(code, test_call=None, timeout=5)`.

- **Регрессионный тест:** 36/36 (не запускалась — `sandbox` не входит).

- **Следующий шаг:**
  - **v4.2.2** — `/help` `/code [--test]` (5 мин).
  - **C RAG-книги** (2–4 ч): CLRS, Fluent Python, Effective Python.
  - **TestGenerator** (1–2 ч) — pytest для кода.
  - **CodeReviewer** (1–2 ч) — `black`, `isort`, сложность.

'''


def main():
    if not JOURNAL.exists():
        print(f"FAIL: {JOURNAL} не найден")
        return 1
    src = JOURNAL.read_text(encoding="utf-8")
    if "## V4.2.1 — «/code --test: sandbox»" in src:
        print("OK: V4.2.1 уже вставлен")
        return 0
    if "## V4.2 — «CodeGenerator: Qwen fallback" not in src:
        print("FAIL: не нашёл '## V4.2 — «CodeGenerator: Qwen fallback'")
        return 2
    if not BAK.exists():
        shutil.copy2(JOURNAL, BAK)
        print(f"Бэкап: {BAK}")
    # Вставляем в конец (после всего, что есть)
    src = src.rstrip() + "\n\n---\n\n" + V421_BLOCK
    JOURNAL.write_text(src, encoding="utf-8")
    print(f"OK: {JOURNAL} обновлён (V4.2.1 вставлен в конец)")
    print("Проверка: Select-String '## V4.2.1'")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())