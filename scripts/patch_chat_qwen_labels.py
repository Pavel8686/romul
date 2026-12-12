"""V4.0.3-fix: заменить 'Saiga-7B' на 'Qwen2.5-7B' в chat.py (метки).
Идемпотентно. Бэкап: scripts/chat.py.bak.v403
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v403")

REPLACEMENTS = [
    # /generate-instruct
    ('[Saiga-7B, ~8 tok/s, 256 токенов ≈ 30 сек...]',
     '[Qwen2.5-7B, ~8 tok/s, 256 токенов ≈ 30 сек...]'),
    # /ask --llm
    ('[Saiga-7B пересказ {len(texts)} chunks, ',
     '[Qwen2.5-7B пересказ {len(texts)} chunks, '),
    # /help
    ('/generate-instruct <промт>   — Saiga-7B: генерация (v4.0, ~8 tok/s, 30 сек)',
     '/generate-instruct <промт>   — Qwen2.5-7B: генерация (v4.0.3, ~8 tok/s, 30 сек)'),
    ('/ask --llm <вопрос>          — RAG + Saiga-7B пересказ (v4.0, ~40 сек)',
     '/ask --llm <вопрос>          — RAG + Qwen2.5-7B пересказ (v4.0.3, ~30 сек)'),
]

def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")

    if "Qwen2.5-7B" in src and "Saiga-7B" not in src:
        print("OK: уже Qwen2.5-7B (Saiga-7B не найден)")
        return 0

    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")

    applied = []
    for old, new in REPLACEMENTS:
        if old in src:
            src = src.replace(old, new, 1)
            applied.append(f"  заменено: {old[:60]}...")
        else:
            applied.append(f"  WARN: не найдено: {old[:60]}...")

    CHAT.write_text(src, encoding="utf-8")
    for a in applied:
        print(a)
    print(f"\nOK: {CHAT} обновлён")
    print("Проверка: python -m py_compile .\\scripts\\chat.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())