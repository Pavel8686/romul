"""
build_corpus.py
B8 — Сборка большого корпуса. Контейнер language.

Читает все тексты из data/books/ и data/corpus/, объединяет в один файл.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from knowledge_reader import KnowledgeReader


def collect_texts(root):
    """Собирает все тексты из books/ и corpus/."""
    reader = KnowledgeReader(root)
    texts = []

    # 1. books/ — PDF и TXT
    books_dir = root / "data" / "books"
    if books_dir.exists():
        for path in books_dir.iterdir():
            if path.suffix.lower() in (".txt", ".pdf"):
                print(f"  Читаем: {path.name}")
                try:
                    text, _ = reader.read(path)
                    texts.append(text)
                except Exception as e:
                    print(f"    Ошибка: {e}")

    # 2. corpus/ — TXT (включая big/)
    corpus_dir = root / "data" / "corpus"
    if corpus_dir.exists():
        for path in corpus_dir.rglob("*.txt"):
            if path.name == "corpus.txt":
                continue  # не включаем себя
            print(f"  Читаем: {path.name}")
            try:
                texts.append(reader.read_txt(path))
            except Exception as e:
                print(f"    Ошибка: {e}")

    return "\n\n".join(texts)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    print("=" * 60)
    print("Сборка корпуса")
    print("=" * 60)
    print()

    text = collect_texts(root)
    text = KnowledgeReader(root).clean_text(text)

    output = root / "data" / "corpus" / "big" / "corpus.txt"
    output.parent.mkdir(parents=True, exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        f.write(text)

    print()
    print(f"Корпус: {output}")
    print(f"Символов: {len(text):,}")
    print(f"Слов: ~{len(text.split()):,}")
    print()
    print("=" * 60)
    print("Корпус собран.")
    print("=" * 60)