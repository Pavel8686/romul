"""V4.3.1: rag.py — QUERY_SYNONYMS (бинарный поиск -> binary search).
Идемпотентно. Бэкап: scripts/rag.py.bak.v431
"""
import shutil
from pathlib import Path

RAG = Path("scripts/rag.py")
BAK = Path("scripts/rag.py.bak.v431")

# Добавляем в QUERY_SYNONYMS (если есть) или создаём
NEW_SYNONYMS = '''
# V4.3.1: QUERY_SYNONYMS (рус -> англ, для BM25)
_QUERY_SYNONYMS = {
    "бинарный поиск": "binary search",
    "стек": "stack",
    "очередь": "queue",
    "сортировка": "sort",
    "быстрая сортировка": "quicksort quick sort",
    "пузырьком": "bubble sort",
    "слиянием": "merge sort",
    "паттерн": "pattern",
    "singleton": "singleton",
    "одиночка": "singleton",
    "дерево": "tree",
    "граф": "graph",
    "хэш": "hash",
    "таблица": "table",
    "рекурсия": "recursion",
    "мемоизация": "memoization",
    "динамическое программирование": "dynamic programming dp",
}
'''


def main():
    if not RAG.exists():
        print(f"FAIL: {RAG} не найден")
        return 1
    src = RAG.read_text(encoding="utf-8")
    if "_QUERY_SYNONYMS" in src:
        print("OK: _QUERY_SYNONYMS уже есть")
        return 0
    # Найти точку вставки (после импортов)
    anchor = "class RAG:"
    if anchor not in src:
        print("FAIL: не нашёл 'class RAG:'")
        return 2
    if not BAK.exists():
        shutil.copy2(RAG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(anchor, NEW_SYNONYMS + "\n\n" + anchor, 1)
    RAG.write_text(src, encoding="utf-8")
    print(f"OK: {RAG} обновлён (+_QUERY_SYNONYMS)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())