"""
reclassify.py
V3.10.7 — Переклассификация: удалить из general, загрузить в finance.
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore


# Книги, которые нужно переклассифицировать
RECLASSIFY = {
    # Финансы
    "tehnicheskiy-analiz-f-yuchersnyh-rynkov-teoriya-i-praktika": "finance",
    "forex-teoriya-psihologiya-praktika": "finance",
    "psihologiya-investirovaniya-kak-perestat-delat-gluposti-so-svoimi-den-gami": "finance",
    "book_ta": "finance",
    # Python
    "book_python": "coding",
    # execsum (2) — оставляем в general (непонятно, что это)
}


def reclassify(root=None):
    """Переклассифицирует книги из general в finance."""
    if root is None:
        root = Path(__file__).resolve().parent.parent
    root = Path(root)

    vstore = VectorStore(root)

    print("=" * 60)
    print("Переклассификация книг")
    print("=" * 60)

    # Получаем все документы из general
    general_col = vstore.get_collection("knowledge_general")
    data = general_col.get(include=["metadatas", "documents"])

    print(f"Всего в general: {len(data['ids'])}")

    # Группируем по источнику
    to_move = []  # [(id, document, metadata, target_collection)]

    for i, meta in enumerate(data["metadatas"]):
        source = meta.get("source", "")
        # Проверяем, нужно ли переклассифицировать
        for key, target in RECLASSIFY.items():
            if key.lower() in source.lower():
                to_move.append({
                    "id": data["ids"][i],
                    "document": data["documents"][i],
                    "metadata": meta,
                    "target": target,
                })
                break

    print(f"Найдено для переклассификации: {len(to_move)}")

    if not to_move:
        print("Нечего переклассифицировать.")
        return {"moved": 0}

    # Показываем статистику
    by_source = {}
    for item in to_move:
        src = item["metadata"].get("source", "unknown")
        by_source[src] = by_source.get(src, 0) + 1

    print("\nПо источникам:")
    for src, count in by_source.items():
        print(f"  {src}: {count}")

    # Подтверждение
    print(f"\nПереместить {len(to_move)} chunks из general в finance?")
    confirm = input("Введи 'yes' для подтверждения: ")

    if confirm.lower() != "yes":
        print("Отменено.")
        return {"moved": 0}

    # Удаляем из general
    ids_to_delete = [item["id"] for item in to_move]
    general_col.delete(ids=ids_to_delete)
    print(f"\nУдалено из general: {len(ids_to_delete)}")

    # Загружаем в finance
    finance_col = vstore.get_collection("knowledge_finance")

    documents = [item["document"] for item in to_move]
    metadatas = [item["metadata"] for item in to_move]
    ids = [item["id"] for item in to_move]

    finance_col.add(
        documents=documents,
        metadatas=metadatas,
        ids=ids,
    )
    print(f"Загружено в finance: {len(ids)}")

    # Статистика
    print(f"\n--- Итого ---")
    print(f"  general: {general_col.count()}")
    print(f"  finance: {finance_col.count()}")

    print("=" * 60)
    print("Переклассификация завершена.")
    print("=" * 60)

    return {"moved": len(ids)}


if __name__ == "__main__":
    reclassify()