"""V4.3.1: rag.py — +17 синонимов в QUERY_SYNONYMS (рус -> англ).
Идемпотентно. Бэкап: scripts/rag.py.bak.v431b
"""
import shutil
from pathlib import Path

RAG = Path("scripts/rag.py")
BAK = Path("scripts/rag.py.bak.v431b")

ANCHOR = 'QUERY_SYNONYMS = {'
NEW_TERMS = '''QUERY_SYNONYMS = {
    # V4.3.1: рус -> англ (coding)
    "бинарный поиск": "binary search",
    "стек": "stack",
    "очередь": "queue",
    "сортировка": "sort",
    "быстрая сортировка": "quicksort quick sort",
    "пузырьком": "bubble sort",
    "слиянием": "merge sort",
    "паттерн": "pattern",
    "singleton": "singleton одиночка",
    "одиночка": "singleton",
    "дерево": "tree",
    "граф": "graph",
    "хэш": "hash",
    "таблица": "table",
    "рекурсия": "recursion",
    "мемоизация": "memoization",
    "динамическое программирование": "dynamic programming dp",
'''


def main():
    if not RAG.exists():
        print(f"FAIL: {RAG} не найден")
        return 1
    src = RAG.read_text(encoding="utf-8")
    if "V4.3.1: рус -> англ" in src:
        print("OK: V4.3.1 уже применён")
        return 0
    if ANCHOR not in src:
        print("FAIL: не нашёл 'QUERY_SYNONYMS = {'")
        return 2
    if not BAK.exists():
        shutil.copy2(RAG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(ANCHOR, NEW_TERMS, 1)
    RAG.write_text(src, encoding="utf-8")
    print(f"OK: {RAG} обновлён (+17 синонимов)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())