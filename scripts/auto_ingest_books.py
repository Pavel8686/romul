"""
V4.0: auto-download books via annas-archive-cli + ingest.
Usage:
    python scripts/auto_ingest_books.py [--download] [--ingest]
"""
import sys
import subprocess
from pathlib import Path

BOOKS = [
    # (query, category, lang, ext)
    ("Investments Bodie Kane Marcus", "finance", "en", "pdf"),
    ("Economics of Money Banking and Financial Markets Mishkin", "finance", "en", "pdf"),
    ("Principles of Economics Mankiw", "finance", "en", "pdf"),
    ("Macroeconomics Mankiw", "finance", "en", "pdf"),
    ("Python for Data Analysis Wes McKinney", "coding", "en", "pdf"),
    ("Fluent Python Luciano Ramalho", "coding", "en", "pdf"),
    ("Designing Data-Intensive Applications Kleppmann", "coding", "en", "pdf"),
]

ROOT = Path(__file__).resolve().parent.parent

def download_book(query, category, lang, ext):
    out_dir = ROOT / "data" / "inbox" / "books" / category
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"=== search: {query} ===")
    # 1) search
    res = subprocess.run(
        ["anna", "search", query, "--lang", lang, "--ext", ext, "--limit", "1"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    print(res.stdout[:500])
    if res.returncode != 0:
        print(f"  search failed: {res.stderr[:200]}")
        return None
    # 2) parse md5 from stdout (первая строка с md5)
    md5 = None
    for line in res.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 1 and len(parts[0]) == 32 and all(c in "0123456789abcdef" for c in parts[0].lower()):
            md5 = parts[0]
            break
    if not md5:
        print("  md5 not found in output")
        return None
    # 3) download (source 2 = slow, без аккаунта)
    out_file = out_dir / f"{query.split()[0].lower()}_{md5[:8]}.pdf"
    print(f"  md5={md5}, downloading to {out_file}")
    dl = subprocess.run(
        ["anna", "download", md5, "--source", "2", "-o", str(out_file)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    print(dl.stdout[:300])
    if dl.returncode != 0:
        print(f"  download failed: {dl.stderr[:300]}")
        return None
    return out_file

def main():
    do_download = "--download" in sys.argv or len(sys.argv) == 1
    if do_download:
        for query, cat, lang, ext in BOOKS:
            f = download_book(query, cat, lang, ext)
            if f:
                print(f"  OK: {f}")
    print("\nГотово. Запусти: python scripts/chat.py -> /inbox scan")

if __name__ == "__main__":
    main()
