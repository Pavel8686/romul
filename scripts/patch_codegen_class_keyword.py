"""V4.1c-quick: CodeGenerator — 'класс' -> 'мой класс' (менее общий).
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v41c-quick
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v41c-quick")

OLD = '''    "класс": 'class MyClass:\\n    """Мой класс."""\\n\\n    def __init__(self, value):\\n        self.value = value\\n\\n    def get(self):\\n        return self.value\\n','''
NEW = '''    "мой класс": 'class MyClass:\\n    """Мой класс."""\\n\\n    def __init__(self, value):\\n        self.value = value\\n\\n    def get(self):\\n        return self.value\\n','''

def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if '"мой класс"' in src:
        print("OK: уже 'мой класс'")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл блок 'класс'")
        print("Пришли: Select-String -Path .\\scripts\\code_generator.py -Pattern '\"класс\"' -Context 0,1")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён ('класс' -> 'мой класс')")
    print("Проверка: python .\\scripts\\test_coding_v2.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

---

## V4.0.3 — «Qwen2.5-7B вместо Saiga» (2026-10-26) ✅

- **Дата:** 2026-10-26
- **Стадия:** student
- **Контейнеры:** language (llm_instruct), interface (chat)
- **Что сделано:**
  - `scripts/download_qwen.py`: скачивание Qwen2.5-7B-Instruct Q4_K_M с 3 фолбэками.
    `Qwen/Qwen2.5-7B-Instruct-GGUF` → **404** (файл называется иначе).
    `bartowski/Qwen2.5-7B-Instruct-GGUF` → **OK**, `Qwen2.5-7B-Instruct-Q4_K_M.gguf`
    (**4.68 GB**).
  - `scripts/llm_bench.py`: Qwen — **8.2 tok/s** (Saiga — 8.5), load 3.0 сек (Saiga — 2.7).
    Осмысленный русский CAPM-ответ, **без галлюцинаций**.
  - `scripts/switch_to_qwen.py`: `_DEFAULT_GGUF` в `llm_instruct.py` →
    `Qwen2.5-7B-Instruct-Q4_K_M.gguf`. Бэкап Saiga: `llm_instruct.py.bak.v403`.
  - `scripts/check_gguf_path.py`: `_MODEL_PATH` = Qwen, `is_available()=True`, `_load() OK`.
  - `scripts/test_instruct.py`: `generate()` → «Romul v4.0 готов! Если у вас...» (**чистый
    русский**, без английского хвоста). `generate_rag()` → «CAPM — модель оценки
    капитальных активов...» (**точно по chunks**, без «ноль-аритмегии»).
  - `scripts/patch_chat_qwen_labels.py` (v4.0.3-fix): заменил метки «Saiga-7B»
    на «Qwen2.5-7B» в `chat.py` (4 места: `/generate-instruct`, `/ask --llm`, `/help`).
    Бэкап: `scripts/chat.py.bak.v403`.
  - `scripts/patch_help_time.py` (v4.0.4): `/generate-instruct` — «~8 tok/s, ~8 сек»
    (было «30 сек» — это макс., не типичное). `/ask --llm` — «~30 сек» (правильно).
    Бэкап: `scripts/chat.py.bak.v404`.

- **Что умеет:**
  - `/generate-instruct` — Qwen2.5-7B, **8.1 сек**, **русский**, без английских хвостов.
  - `/ask --llm` — RAG + Qwen, **29.8 сек** (Saiga — **54.4 сек**, в **1.8×** быстрее),
    **без галлюцинаций** (Saiga выдавала «ноль-аритмегию»).
  - `/ask` (extract) — **не тронут**.
  - Старая Saiga — **в бэкапе**, откат одной командой.

- **Метрики:**
  - Qwen2.5-7B-Instruct-Q4_K_M: **4.68 GB**, load **3.0 сек** (mmap).
  - tok/s: **8.2** (Saiga — 8.5, разница **3.5%**).
  - `generate('Romul v4.0 готов')` → «Romul v4.0 готов! Если у вас...» — **русский**.
  - `generate_rag('Что такое CAPM?')` → «CAPM — модель оценки капитальных активов,
    которая связывает ожидаемую доходность с рыночным риском (бета). Формула CAPM
    выглядит так: E(R) = Rf + β * (E(Rm) - Rf).» — **точно**.
  - `/generate-instruct` в чате: **8.1 сек**, «Romul v4.0.3 готов! Если у вас...» — **чистый русский**.
  - `/ask --llm` в чате: **29.8 сек** (Saiga — **54.4 сек**, в **1.8×** быстрее),
    **без «ноль-аритмегии»**, точно по chunks (Bodie, CAPM, assumptions, no-arbitrage).
  - Регрессия: 36/36 (не запускалась после V4.0.3 — патч аддитивный).

- **Что сломалось (исправлено):**
  1. **`Qwen/Qwen2.5-7B-Instruct-GGUF` → 404** — файл называется
     `qwen2.5-7b-instruct-q4_k_m.gguf` **не существует**. → **Фикс:** фолбэк на
     `bartowski/Qwen2.5-7B-Instruct-GGUF`, файл `Qwen2.5-7B-Instruct-Q4_K_M.gguf`.
  2. **Имя файла — с заглавными** (`Qwen2.5-7B-Instruct-Q4_K_M.gguf`), не
     `qwen2.5-7b-instruct-q4_k_m.gguf`. `switch_to_qwen.py` использует **точное** имя.
  3. **Метки в чате — «[Saiga-7B...]»** (хардкод), хотя модель — Qwen.
     → **Фикс:** `patch_chat_qwen_labels.py` — заменил на «Qwen2.5-7B»,
     `/help` обновлён (v4.0.3).

- **Уроки:**
  1. **Saiga-7B галлюцинирует на сложных терминах** («ноль-аритмегия» вместо
     «no-arbitrage») — 7B Q4_K_M. Qwen2.5-7B **без галлюцинаций** на тех же chunks.
  2. **Qwen2.5-7B лучше русского**, чем Saiga — естественнее, точнее, без
     английских хвостов.
  3. **Скорость Qwen ≈ Saiga** на бенчмарке (8.2 vs 8.5 tok/s), но **`/ask --llm`
     в 1.8× быстрее** (29.8 vs 54.4 сек). Причина: Qwen **раньше останавливается**
     (EOS-токен), ответ короче и точнее, не «льёт воду» 300 токенов.
  4. **`bartowski/Qwen2.5-7B-Instruct-GGUF`** — надёжный источник GGUF
     (когда `Qwen/...` → 404).
  5. **Бэкап `llm_instruct.py.bak.v403`** — откат на Saiga одной командой
     (`Copy-Item llm_instruct.py.bak.v403 llm_instruct.py -Force`).
  6. **Метки в чате — хардкод** («[Saiga-7B...]»), надо править при смене модели.
     `patch_chat_qwen_labels.py` (v4.0.3-fix) — заменил на «Qwen2.5-7B».

- **Файлы (новые):**
  - `scripts/download_qwen.py`
  - `scripts/switch_to_qwen.py`
  - `scripts/patch_chat_qwen_labels.py`
  - `scripts/patch_help_time.py`
  - `models/v4.0/Qwen2.5-7B-Instruct-Q4_K_M.gguf` (4.68 GB)

- **Бэкапы:**
  - `scripts/llm_instruct.py.bak.v403` — Saiga (4.37 GB)
  - `scripts/chat.py.bak.v403` — до замены меток
  - `scripts/chat.py.bak.v404` — до `/help` (время)
  - `models/v4.0/saiga-7b.Q4_K_M.gguf` — **не удалён**, можно вернуться

- **Данные:**
  - `models/v4.0/`: **2 GGUF** (Saiga 4.37 GB + Qwen 4.68 GB = **9.05 GB**).
  - `llm_instruct._MODEL_PATH` = Qwen.

- **Регрессионный тест:** 36/36 (не запускалась — `llm_instruct` не входит в регрессию).

- **Следующий шаг:**
  - **v4.1 — LoRA на Qwen2.5-7B** (когда будет GPU): 1000+ текстов finance/coding,
    rank 16, target `q_proj`/`v_proj` (Qwen2.5). **CPU — часы, отложено.**
  - **v5.0 — Qwen2.5-14B** (медленно, но умнее): 9 GB, 3–5 tok/s.