"""V4.0.3: вставить блок V4.0.3 в romul_journal.md перед ## V4.1."""
import shutil
from pathlib import Path

JOURNAL = Path("romul_journal.md")
BAK = Path("romul_journal.md.bak.v403")

V403_BLOCK = """## V4.0.3 — «Qwen2.5-7B вместо Saiga» (2026-10-26) ✅

- **Дата:** 2026-10-26
- **Стадия:** student
- **Контейнеры:** language (llm_instruct), interface (chat)
- **Что сделано:**
  - `scripts/download_qwen.py`: Qwen2.5-7B-Instruct Q4_K_M (bartowski, 4.68 GB).
  - `scripts/llm_bench.py`: 8.2 tok/s, без галлюцинаций.
  - `scripts/switch_to_qwen.py`: `_DEFAULT_GGUF` → Qwen. Бэкап Saiga.
  - `scripts/test_instruct.py`: чистый русский, без «ноль-аритмегии».
  - `scripts/patch_chat_qwen_labels.py`: «Saiga-7B» → «Qwen2.5-7B».
  - `scripts/patch_help_time.py`: `/generate-instruct` — «~8 tok/s, ~8 сек».

- **Что умеет:**
  - `/generate-instruct` — 8.1 сек, чистый русский.
  - `/ask --llm` — 29.8 сек (Saiga — 54.4, в 1.8× быстрее), без галлюцинаций.
  - `/ask` (extract) — не тронут. Saiga — в бэкапе.

- **Метрики:**
  - Qwen2.5-7B Q4_K_M: 4.68 GB, load 3.0 сек, 8.2 tok/s.
  - `/generate-instruct`: 8.1 сек. `/ask --llm`: 29.8 сек.

- **Уроки:**
  1. Saiga галлюцинирует. Qwen — нет.
  2. Qwen `/ask --llm` в 1.8× быстрее.
  3. bartowski — надёжный источник.
  4. Метки в чате — хардкод.

- **Следующий шаг:** v4.1 — LoRA (GPU); v5.0 — Qwen2.5-14B.

"""

def main():
    if not JOURNAL.exists():
        print(f"FAIL: {JOURNAL} не найден")
        return 1
    src = JOURNAL.read_text(encoding="utf-8")
    if "## V4.0.3 — «Qwen2.5-7B вместо Saiga»" in src:
        print("OK: V4.0.3 уже вставлен")
        return 0
    anchor = "## V4.1 — «Coding: Router + CodeGenerator» (2026-10-26) ✅"
    if anchor not in src:
        print("FAIL: не нашёл '## V4.1 — «Coding: Router + CodeGenerator» (2026-10-26) ✅'")
        return 2
    if not BAK.exists():
        shutil.copy2(JOURNAL, BAK)
        print(f"Бэкап: {BAK}")
    new_block = "---\n\n" + V403_BLOCK + "---\n\n" + anchor
    src = src.replace(anchor, new_block, 1)
    JOURNAL.write_text(src, encoding="utf-8")
    print(f"OK: {JOURNAL} обновлён (V4.0.3 вставлен перед V4.1)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
