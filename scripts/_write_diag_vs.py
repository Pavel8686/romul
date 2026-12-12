# G:\Romul\scripts\_write_diag_vs.py
from pathlib import Path
CONTENT = r'''# G:\Romul\scripts\_diag_vs.py
"""Диагностика VectorStore: импорт, init, search."""
import sys, os, traceback
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

print("=== import scripts.vector_store ===")
try:
    from scripts.vector_store import VectorStore
    print("  OK:", VectorStore)
except Exception as e:
    print(f"  FAIL: {e}")
    traceback.print_exc()
    sys.exit(1)

print("\n=== init VectorStore() ===")
try:
    vs = VectorStore()
    print(f"  OK, model_key: {getattr(vs, 'model_key', '?')}")
    print(f"  db_path: {getattr(vs, 'db_path', '?')}")
    print(f"  client: {type(vs.client).__name__ if hasattr(vs, 'client') else '?'}")
except Exception as e:
    print(f"  FAIL: {e}")
    traceback.print_exc()
    sys.exit(2)

print("\n=== search('функция сложения', k=2) ===")
try:
    hits = vs.search("функция сложения", k=2)
    print(f"  hits: {len(hits)}")
    for h in hits:
        print(f"    {h.get('id')} -> {str(h.get('text', ''))[:80]}")
except Exception as e:
    print(f"  FAIL: {e}")
    traceback.print_exc()
    sys.exit(3)

print("\n=== ok ===")
'''
out = Path(r"G:\Romul\scripts\_diag_vs.py")
out.write_text(CONTENT, encoding="utf-8")
print(f"written: {out} ({out.stat().st_size} bytes)")