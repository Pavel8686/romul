"""V4.10j: DjvuProcessor — отдельная обработка DJVU (dpi=150, lang=rus).
Использование: python scripts/djvu_processor.py [--limit N] [--skip name]
"""
import sys
from pathlib import Path
sys.path.insert(0, "scripts")
from knowledge_reader import KnowledgeReader

DJVU_DIR = Path("data/inbox/djvu")

def process_all(limit=None, skip=()):
    """Обработать DJVU в data/inbox/djvu/."""
    if not DJVU_DIR.exists():
        print(f"FAIL: {DJVU_DIR} не существует")
        return 1
    files = sorted(DJVU_DIR.rglob("*.djvu"))
    if skip:
        files = [p for p in files if not any(s in p.name.lower() for s in skip)]
    if limit:
        files = files[:limit]
    print(f"DJVU: {len(files)}")
    for p in files:
        print(f"  {p.name[:70]}")

    reader = KnowledgeReader(".")
    ok, fail = 0, 0
    for p in files:
        try:
            print(f"\n=== {p.name[:70]} ===")
            result = reader.ingest(p, topic="coding", source_name=p.stem)
            if result and result.get("chunks", 0) > 0:
                print(f"  ✅ OK: {result['chunks']} chunks")
                ok += 1
            else:
                print(f"  ❌ FAIL: {result}")
                fail += 1
        except Exception as e:
            print(f"  ❌ ERROR: {type(e).__name__}: {e}")
            fail += 1
    print(f"\nИтого: OK {ok}, FAIL {fail}")
    return 0 if fail == 0 else 1

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--skip", nargs="*", default=[])
    args = ap.parse_args()
    sys.exit(process_all(limit=args.limit, skip=args.skip))