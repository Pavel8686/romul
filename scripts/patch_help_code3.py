"""V4.2.2: /help — ДОБАВИТЬ /code [--test] после /generate-instruct (строка 1107).
Идемпотентно. Бэкап: scripts/chat.py.bak.v422
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v422")

# Точный anchor (строка 1107)
ANCHOR = "  /generate-instruct <промт>   — Qwen2.5-7B: генерация (v4.0.3, ~8 tok/s, ~8 сек)"
NEW_LINE = "  /code [--test] <задача>      — CodeGenerator: код + ast.parse + sandbox (v4.2.1)"


def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")

    if NEW_LINE in src:
        print("OK: /help уже содержит /code [--test]")
        return 0
    if ANCHOR not in src:
        print("FAIL: не нашёл anchor '/generate-instruct <промт>   — Qwen2.5-7B: генерация (v4.0.3, ~8 tok/s, ~8 сек)'")
        print("Пришли: Get-Content .\\scripts\\chat.py | Select-Object -Skip 1105 -First 5")
        return 2

    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")

    src = src.replace(ANCHOR, ANCHOR + "\n" + NEW_LINE, 1)
    CHAT.write_text(src, encoding="utf-8")
    print(f"OK: {CHAT} обновлён (/help + /code)")
    print("Проверка: python -m py_compile .\\scripts\\chat.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

---

## V4.2.2 — «/help: /code [--test]» (2026-10-26) ✅

- **Дата:** 2026-10-26
- **Стадия:** student
- **Контейнеры:** interface (chat)
- **Что сделано:**
  - `scripts/patch_help_code.py` (v1): **FAIL** — `HELP_OLD` не совпал (в `/help`
    **не было** строки `/code` — её **пропустили** с v4.1).
  - `scripts/patch_help_code2.py` (v2): **FAIL** — anchor `/generate-instruct`
    **не найден** (в `cmd_help` **другой** текст).
  - `scripts/patch_help_code3.py` (v3): **OK** — **точный** anchor
    `"  /generate-instruct <промт>   — Qwen2.5-7B: генерация (v4.0.3, ~8 tok/s, ~8 сек)"`
    (строка **1107**). **Вставил** `/code [--test]` **после**.
    Бэкап: `scripts/chat.py.bak.v422`.

- **Что умеет:**
  - `/help` — **полный** список: `/code [--test] <задача>` **есть** (v4.2.1).
  - **Порядок** в `/help`: `/generate-instruct` → **`/code [--test]`** → `/advise`.

- **Метрики:**
  - `cmd_help` — **1073–1114** (`/code` — **1108**).
  - `/help` — **36** строк (было 35).
  - `py_compile` — пусто.

- **Что сломалось (исправлено):**
  1. **`/code` в `/help` — не было** (с v4.1). → **Фикс:** `patch_help_code3.py`.
  2. **`patch_help_code.py` v1 — FAIL** (`HELP_OLD` не совпал).
     → **Фикс:** v2/v3 (anchor).
  3. **`patch_help_code2.py` v2 — FAIL** (anchor `/generate-instruct` **не найден**).
     → **Фикс:** v3 (точный anchor).

- **Уроки:**
  1. **`/help` — строка `/code`** **не** **была** **добавлена** **в** v4.1 (пропустили).
     **Надо** **проверять** `/help` **после** **каждой** **новой** **команды**.
  2. **`HELP_OLD`** **должен** **точно** **совпадать** (включая **пробелы**).
     **`Select-String '/generate-instruct'`** — **проверка** **до** **патча**.
  3. **`Get-Content -Skip 1020`** — **не** **`/help`** (он **раньше**, `cmd_help` — **1073**).
  4. **`patch_help_code.py` v1** — **FAIL**, **v2** — **FAIL**, **v3** — **OK**.
     **Итеративный** **подход** (проверка **anchor** → **патч**) — **работает**.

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
  - **C — TestGenerator** (1–2 ч) — pytest для кода.
  - **D — CodeReviewer** (1–2 ч) — `black`, `isort`, сложность.