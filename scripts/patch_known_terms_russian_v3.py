"""V4.3.1: rag.py — + русские термины в _KNOWN_TERMS (bm25_only).
Точный OLD_8 (с kdj, vwap, pivot, ichimoku, sar, parabolic, python, numpy, ...).
Идемпотентно. Бэкап: scripts/rag.py.bak.v431f
"""
import shutil
from pathlib import Path

RAG = Path("scripts/rag.py")
BAK = Path("scripts/rag.py.bak.v431f")

OLD = '''        _KNOWN_TERMS = {
            "macd", "rsi", "atr", "bollinger", "ema", "sma", "adx", "cci",
            "obv", "va", "adl", "roc", "mfi", "stochastic", "fibonacci",
            "kdj", "vwap", "pivot", "ichimoku", "sar", "parabolic",
            "python", "numpy", "pandas", "def", "class", "import",
        }'''

NEW = '''        _KNOWN_TERMS = {
            "macd", "rsi", "atr", "bollinger", "ema", "sma", "adx", "cci",
            "obv", "va", "adl", "roc", "mfi", "stochastic", "fibonacci",
            "kdj", "vwap", "pivot", "ichimoku", "sar", "parabolic",
            "python", "numpy", "pandas", "def", "class", "import",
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
        print("FAIL: не нашёл точный _KNOWN_TERMS")
        print("Пришли: Get-Content .\\scripts\\rag.py | Select-Object -Skip 333 -First 8")
        return 2
    if not BAK.exists():
        shutil.copy2(RAG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    RAG.write_text(src, encoding="utf-8")
    print(f"OK: {RAG} обновлён (+20 русских терминов в _KNOWN_TERMS)")
    print("Проверка: python -m py_compile .\\scripts\\rag.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())