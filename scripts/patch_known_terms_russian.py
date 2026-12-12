"""V4.3.1: rag.py — + русские термины в _KNOWN_TERMS (bm25_only).
Проблема: dist > 0.4 для русских терминов (paraphrase weak).
Фикс: bm25_only для одиночка/singleton/стек/stack/...
Идемпотентно. Бэкап: scripts/rag.py.bak.v431d
"""
import shutil
from pathlib import Path

RAG = Path("scripts/rag.py")
BAK = Path("scripts/rag.py.bak.v431d")

OLD = '''        _KNOWN_TERMS = {
            "macd", "rsi", "atr", "bollinger", "ema", "sma", "adx", "cci",
            "obv", "va", "adl", "roc", "mfi", "stochastic", "fibonacci",
        }'''

NEW = '''        _KNOWN_TERMS = {
            "macd", "rsi", "atr", "bollinger", "ema", "sma", "adx", "cci",
            "obv", "va", "adl", "roc", "mfi", "stochastic", "fibonacci",
            # V4.3.1: русские coding-термины (paraphrase weak -> bm25_only)
            "одиночка", "singleton", "стек", "stack", "очередь", "queue",
            "бинарный", "binary", "сортировка", "sort", "пузырьком",
            "дерево", "tree", "граф", "graph", "хэш", "hash",
            "рекурсия", "recursion", "мемоизация", "memoization",
        }'''


def main():
    if not RAG.exists():
        print(f"FAIL: {RAG} не найден")
        return 1
    src = RAG.read_text(encoding="utf-8")
    if "V4.3.1: русские coding-термины" in src:
        print("OK: V4.3.1 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл '_KNOWN_TERMS' блок")
        print("Пришли: Select-String -Path .\\scripts\\rag.py -Pattern '_KNOWN_TERMS' -Context 0,10")
        return 2
    if not BAK.exists():
        shutil.copy2(RAG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    RAG.write_text(src, encoding="utf-8")
    print(f"OK: {RAG} обновлён (+20 русских терминов)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())