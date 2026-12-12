"""
collect_lora_data.py
Собирает данные для LoRA из новостей, книг, статей.
"""
import sys
import json
import sqlite3
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def collect_news(db_path, limit=200):
    """Собирает новости."""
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


def collect_books(books_dir, limit=50):
    """Собирает книги."""
    from knowledge_reader import KnowledgeReader
    reader = KnowledgeReader()

    texts = []
    for path in Path(books_dir).iterdir():
        if path.suffix.lower() in (".txt", ".pdf"):
            try:
                text, _ = reader.read(path)
                text = reader.clean_text(text)
                if text and len(text) > 500:
                    texts.append(text[:2000])  # первые 2000 символов
                    if len(texts) >= limit:
                        break
            except Exception:
                continue
    return texts


def collect_processed(processed_dir, limit=50):
    """Собирает обработанные статьи."""
    from knowledge_reader import KnowledgeReader
    reader = KnowledgeReader()

    texts = []
    for path in Path(processed_dir).iterdir():
        if path.suffix.lower() in (".txt", ".md"):
            try:
                text = reader.read_txt(path)
                text = reader.clean_text(text)
                if text and len(text) > 100:
                    texts.append(text[:2000])
                    if len(texts) >= limit:
                        break
            except Exception:
                continue
    return texts


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent

    print("=" * 60)
    print("Сбор данных для LoRA")
    print("=" * 60)

    # 1. Новости
    news = collect_news(root / "data" / "finance" / "finance.db", limit=100)
    print(f"Новостей: {len(news)}")

    # 2. Книги
    books = collect_books(root / "data" / "books", limit=20)
    print(f"Книг: {len(books)}")

    # 3. Processed
    processed = collect_processed(root / "data" / "inbox" / "processed", limit=20)
    print(f"Статей: {len(processed)}")

    # Объединяем
    all_texts = news + books + processed
    print(f"\nВсего текстов: {len(all_texts)}")
    print(f"Символов: {sum(len(t) for t in all_texts):,}")

    # Сохраняем
    output = root / "data" / "lora_data.json"
    with open(output, "w", encoding="utf-8") as f:
        json.dump(all_texts, f, ensure_ascii=False, indent=2)

    print(f"Сохранено: {output}")