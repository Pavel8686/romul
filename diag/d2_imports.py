import _tee
import sys, inspect
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
print("=" * 70)
print("D2 IMPORT RESOLUTION (inspection only, nothing instantiated)")
print("=" * 70)
print("scripts/__init__.py exists:", (ROOT / "scripts" / "__init__.py").exists())

import vector_store as A
from scripts import vector_store as B
print("import vector_store         ->", A.__file__)
print("from scripts import ...     ->", B.__file__)
print("SAME module object (A is B) ->", A is B)
if not (A is B):
    print("  ==> два разных объекта модуля = два PersistentClient при инстанциации")

for tag, M in (("A", A), ("B", B)):
    try:
        s = inspect.signature(M.VectorStore.__init__)
        print("[%s] model_key default = %r" % (tag, s.parameters["model_key"].default))
        src = inspect.getsource(M.VectorStore.search)
        print("[%s] search() e5 query-prefix (_is_e5) = %s" % (tag, "_is_e5" in src))
        print("[%s] get_all has batch_size = %s" % (tag, "batch_size" in inspect.signature(M.VectorStore.get_all).parameters))
    except Exception as e:
        print("[%s] ERR %s: %s" % (tag, type(e).__name__, e))

print("\n--- EMBEDDER ---")
import embedder as E
print("file:", E.__file__)
try:
    print("__init__:", inspect.signature(E.Embedder.__init__))
except Exception as e:
    print("sig ERR", e)
print("\n===== Embedder.__init__ source =====")
try:
    print(inspect.getsource(E.Embedder.__init__))
except Exception as e:
    print("ERR", e)
print("\n===== Embedder.embed source =====")
try:
    print(inspect.getsource(E.Embedder.embed))
except Exception as e:
    print("ERR", e)
print("\n===== Embedder.embed_batch source =====")
try:
    print(inspect.getsource(E.Embedder.embed_batch))
except Exception as e:
    print("ERR", e)
print("\nD2 DONE")
