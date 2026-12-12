"""V4.2.2: вставить блок V4.2.2 в romul_journal.md (в конец).
Идемпотентно. Бэкап: romul_journal.md.bak.v422
"""
import shutil
from pathlib import Path

JOURNAL = Path("romul_journal.md")
BAK = Path("romul_journal.md.bak.v422")

V422_BLOCK = '''## V4.2.2 — «/help: /code [--test]» (2026-10-26) ✅

- **Дата:** 2026-10-26
- **Стадия:** student
- **Контейнеры:** interface (chat)
- **Что сделано:**
  - `scripts/patch_help_code.py` (v1): **FAIL** — `HELP_OLD` не совпал.
  - `scripts/patch_help_code2.py` (v2): **FAIL** — anchor `/generate-instruct`
    не найден.
  - `scripts/patch_help_code3.py` (v3): **OK** — точный anchor (строка 1107),
    вставил `/code [--test]` после `/generate-instruct`.
    Бэкап: `scripts/chat.py.bak.v422`.

- **Что умеет:**
  - `/help` — полный список, `/code [--test] <задача>` есть.
  - Порядок: `/generate-instruct` → `/code [--test]` → `/advise`.

- **Метрики:**
  - `cmd_help` — 1073–1114 (`/code` — 1108).
  - `/help` — 36 строк (было 35).
  - `py_compile` — пусто.

- **Что сломалось (исправлено):**
  1. `/code` в `/help` — не было (с v4.1). → `patch_help_code3.py`.
  2. `patch_help_code.py` v1 — FAIL (HELP_OLD не совпал).
  3. `patch_help_code2.py` v2 — FAIL (anchor не найден).

- **Уроки:**
  1. `/help` — строка `/code` не была добавлена в v4.1 (пропустили).
  2. `HELP_OLD` должен точно совпадать. `Select-String` — проверка до патча.
  3. `Get-Content -Skip 1020` — не `/help` (он раньше, `cmd_help` — 1073).
  4. Итеративный подход (проверка anchor → патч) — работает.

- **Файлы (новые):**
  - `scripts/patch_help_code.py` (v1, FAIL)
  - `scripts/patch_help_code2.py` (v2, FAIL)
  - `scripts/patch_help_code3.py` (v3, OK)

- **Бэкапы:**
  - `scripts/chat.py.bak.v422` — до `/help` патча

- **Данные:**
  - `chat.py`: `cmd_help` (1073–1114), `/code [--test]` — 1108.

- **Регрессионный тест:** 36/36 (не запускалась — `/help` не входит).

- **Следующий шаг:**
  - **B — RAG-книги** (2–4 ч): CLRS, Fluent Python, Effective Python.
  - **C — TestGenerator** (1–2 ч).
  - **D — CodeReviewer** (1–2 ч).

'''


def main():
    if not JOURNAL.exists():
        print(f"FAIL: {JOURNAL} не найден")
        return 1
    src = JOURNAL.read_text(encoding="utf-8")
    if "## V4.2.2 — «/help: /code [--test]»" in src:
        print("OK: V4.2.2 уже вставлен")
        return 0
    if "## V4.2.1 — «/code --test: sandbox»" not in src:
        print("FAIL: не нашёл '## V4.2.1 — «/code --test: sandbox»'")
        return 2
    if not BAK.exists():
        shutil.copy2(JOURNAL, BAK)
        print(f"Бэкап: {BAK}")
    src = src.rstrip() + "\n\n---\n\n" + V422_BLOCK
    JOURNAL.write_text(src, encoding="utf-8")
    print(f"OK: {JOURNAL} обновлён (V4.2.2 вставлен в конец)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())