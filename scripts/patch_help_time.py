"""V4.0.4: /help — честное время (8.1 сек /generate-instruct, 29.8 сек /ask --llm).
Идемпотентно. Бэкап: scripts/chat.py.bak.v404
"""
import shutil
from pathlib import Path

CHAT = Path("scripts/chat.py")
BAK = Path("scripts/chat.py.bak.v404")

REPLACEMENTS = [
    (
        "/generate-instruct <промт>   — Qwen2.5-7B: генерация (v4.0.3, ~8 tok/s, 30 сек)",
        "/generate-instruct <промт>   — Qwen2.5-7B: генерация (v4.0.3, ~8 tok/s, ~8 сек)",
    ),
    (
        "/ask --llm <вопрос>          — RAG + Qwen2.5-7B пересказ (v4.0.3, ~30 сек)",
        "/ask --llm <вопрос>          — RAG + Qwen2.5-7B пересказ (v4.0.3, ~30 сек)",
    ),
]

def main():
    if not CHAT.exists():
        print(f"FAIL: {CHAT} не найден")
        return 1
    src = CHAT.read_text(encoding="utf-8")

    # Проверка идемпотентности
    if "~8 сек" in src and "~8 tok/s, ~8 сек" in src:
        print("OK: уже v4.0.4 (честное время)")
        return 0

    if not BAK.exists():
        shutil.copy2(CHAT, BAK)
        print(f"Бэкап: {BAK}")

    applied = []
    for old, new in REPLACEMENTS:
        if old in src:
            if old == new:
                applied.append(f"  пропущено (уже правильно): {old[:50]}...")
            else:
                src = src.replace(old, new, 1)
                applied.append(f"  заменено: {old[:50]}...")
        else:
            applied.append(f"  WARN: не найдено: {old[:50]}...")

    CHAT.write_text(src, encoding="utf-8")
    for a in applied:
        print(a)
    print(f"\nOK: {CHAT} обновлён")
    print("Проверка: python -m py_compile .\\scripts\\chat.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())