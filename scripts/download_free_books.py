"""
V4.0: download legally free Python/ML books.
Sources: official author sites, GitHub, open online editions.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOKS = [
    {
        "name": "Think Python 3rd Edition (Allen Downey)",
        "url": "https://allendowney.github.io/ThinkPython/",
        "type": "html",  # онлайн-книга, скачивать нечего — читать в браузере
        "category": "coding",
    },
    {
        "name": "Automate the Boring Stuff 3rd Ed (Al Sweigart)",
        "url": "https://automatetheboringstuff.com/",
        "type": "html",
        "category": "coding",
    },
    {
        "name": "Architecture Patterns with Python (Percival/Gregory)",
        "url": "https://www.cosmicpython.com/book/preface.html",
        "type": "html",
        "category": "coding",
    },
]

def download(url, out_dir, name):
    """Скачать PDF, если есть прямая ссылка. Иначе — открыть в браузере."""
    out_dir.mkdir(parents=True, exist_ok=True)
    # для html-книг прямой PDF нет — предлагаем открыть в браузере
    print(f"  -> {name}")
    print(f"     Открой в браузере: {url}")
    print(f"     (это онлайн-книга, PDF нет — читай на сайте)")
    return None

def main():
    print("=== Легально бесплатные книги (Python) ===")
    for b in BOOKS:
        download(b["url"], ROOT / "data" / "inbox" / "books" / b["category"], b["name"])
    print("\nГотово. Это онлайн-книги — PDF не скачивается, но читать можно бесплатно.")
    print("Для платных (Fluent Python, DDIA) — только вручную через annas-archive.org")

if __name__ == "__main__":
    main()