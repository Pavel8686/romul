"""
prepare_lora_data.py
B24 — Подготовка данных для LoRA. Контейнер coding.

Собирает финансовые тексты из БД и книг.
"""

import sys
import sqlite3
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def collect_news(db_path, limit=50):
    """Собирает новости из БД."""
    conn = sqlite3.connect(str(db_path))
    rows = conn.execute(
        "SELECT title, text FROM news ORDER BY created DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()

    texts = []
    for title, text in rows:
        if title and text:
            texts.append(f"{title}. {text}")
    return texts


def collect_books(books_dir, max_chars=50000):
    """Собирает тексты из книг."""
    from knowledge_reader import KnowledgeReader
    reader = KnowledgeReader()

    texts = []
    total = 0
    for path in Path(books_dir).iterdir():
        if path.suffix.lower() in (".txt", ".pdf"):
            try:
                text, _ = reader.read(path)
                text = reader.clean_text(text)
                if text:
                    texts.append(text[:max_chars // 2])
                    total += len(text)
                    if total >= max_chars:
                        break
            except Exception as e:
                print(f"  Ошибка чтения {path.name}: {e}")
    return texts


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    db_path = root / "data" / "finance" / "finance.db"
    books_dir = root / "data" / "books"
    output = root / "data" / "lora_train.json"

    print("=" * 60)
    print("Подготовка данных для LoRA")
    print("=" * 60)

    # Новости
    print("\n--- Новости ---")
    news = collect_news(db_path, limit=50)
    print(f"  Собрано: {len(news)}")

    # Книги
    print("\n--- Книги ---")
    books = collect_books(books_dir, max_chars=30000)
    print(f"  Собрано: {len(books)}")

    # Объединяем
    all_texts = news + books
    print(f"\nВсего текстов: {len(all_texts)}")
    print(f"Символов: {sum(len(t) for t in all_texts):,}")

    # Сохраняем
    with open(output, "w", encoding="utf-8") as f:
        json.dump(all_texts, f, ensure_ascii=False, indent=2)

    print(f"\nСохранено: {output}")
    print("=" * 60)
    print("Данные готовы.")
    print("=" * 60)