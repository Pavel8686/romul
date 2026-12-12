"""
scripts/fetch_books_legit.py (v2)
Прямые ссылки на легально доступные PDF:
1. Sutton & Barto — incompleteideas.net (официально бесплатно).
2. Мэнкью «Макроэкономика» — math.isu.ru (свободный доступ, поиск).
3. Мишкин «Финансовые рынки» — ijevanlib.ysu.am (свободный доступ, поиск).

НЕ Internet Archive (403), НЕ Stanford (timeout), НЕ LibGen.
"""
import sys
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
FINANCE_DIR = ROOT / "data" / "inbox" / "books" / "finance"
PYTHON_DIR = ROOT / "data" / "inbox" / "books" / "python"
FINANCE_DIR.mkdir(parents=True, exist_ok=True)
PYTHON_DIR.mkdir(parents=True, exist_ok=True)

BOOKS = [
    # (url, filename, dest_dir, timeout)
    (
        "http://incompleteideas.net/book/RLbook2020.pdf",
        "sutton_barto_rl_2020.pdf",
        FINANCE_DIR,
        120,
    ),
    (
        "http://math.isu.ru/ru/chairs/me/files/books/mankiw.pdf",
        "mankiw_macroeconomics_ru.pdf",
        FINANCE_DIR,
        120,
    ),
    (
        "http://ijevanlib.ysu.am/wp-content/uploads/2018/03/mishkin.pdf",
        "mishkin_financial_markets_ru.pdf",
        FINANCE_DIR,
        120,
    ),
]


def fetch(url, filename, dest_dir, timeout):
    dest = dest_dir / filename
    if dest.exists() and dest.stat().st_size > 100_000:
        print(f"  [skip] {filename} уже есть ({dest.stat().st_size/1e6:.1f} MB)")
        return True
    try:
        print(f"  [dl] {url}")
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        r = requests.get(url, timeout=timeout, stream=True, headers=headers)
        r.raise_for_status()
        tmp = dest.with_suffix(".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(16384):
                f.write(chunk)
        tmp.rename(dest)
        print(f"  [ok] {filename} ({dest.stat().st_size/1e6:.1f} MB)")
        return True
    except Exception as e:
        print(f"  [fail] {filename}: {e}")
        return False


def main():
    print("=" * 60)
    print("fetch_books_legit.py (v2) — прямые ссылки")
    print("=" * 60)
    ok = 0
    for url, filename, dest_dir, timeout in BOOKS:
        if fetch(url, filename, dest_dir, timeout):
            ok += 1
    print("\n" + "=" * 60)
    print(f"ГОТОВО: {ok}/{len(BOOKS)}")
    print("=" * 60)
    print("\nДальше:")
    print("  python scripts\\chat.py")
    print("  > /inbox scan")
    print("  > /quit")


if __name__ == "__main__":
    main()