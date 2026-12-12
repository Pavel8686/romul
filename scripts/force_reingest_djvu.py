"""V4.10f: принудительный ингест 8 DJVU (с OCR).
Идемпотентно.
"""
import sys
from pathlib import Path
sys.path.insert(0, "scripts")
from inbox_watcher import InboxWatcher

ROOT = Path(".").resolve()
w = InboxWatcher(ROOT)

# 1. собрать 8 DJVU (из всех processed/)
djvu_files = []
for d in [
    ROOT / "data" / "inbox" / "books" / "coding",
    ROOT / "data" / "inbox" / "books" / "coding" / "processed",
    ROOT / "data" / "inbox" / "books" / "coding" / "processed" / "processed",
    ROOT / "data" / "inbox" / "books" / "finance" / "processed",
    ROOT / "data" / "inbox" / "books" / "python" / "processed",
]:
    if not d.exists():
        continue
    for p in d.rglob("*.djvu"):
        djvu_files.append(p)

print(f"DJVU файлов: {len(djvu_files)}")
for p in djvu_files:
    print(f"  {p.name[:60]}")

# 2. принудительно _process_file
for p in djvu_files:
    try:
        print(f"\n=== {p.name[:60]} ===")
        result = w._process_file("coding", p)
        if result:
            print(f"  ✅ OK: {result.get('chunks', 0)} chunks")
        else:
            print(f"  ❌ FAIL (result=None)")
    except Exception as e:
        print(f"  ❌ ERROR: {type(e).__name__}: {e}")

# 3. сохранить state
w._save_state()
print(f"\nstate: names={len(w.state.get('processed', []))}, hashes={len(w.state.get('processed_hashes', []))}")