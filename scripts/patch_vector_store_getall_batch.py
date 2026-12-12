"""V4.12: vector_store.py — get_all в батчах (было: один col.get() на все документы).

ChromaDB 1.x (Rust) на Windows падает с access violation на col.get() без
limit при >100k documents. Разбиваем на батчи 500 + try/except на каждый.
"""
from pathlib import Path
import re

PATH = Path("scripts/vector_store.py")
src = PATH.read_text(encoding="utf-8")
src_lf = src.replace("\r\n", "\n")

# Найти get_all целиком (до следующего def)
m = re.search(r"(    def get_all\([^\)]*\):.*?)(?=\n    def |\n    # =|\Z)", src_lf, re.DOTALL)
if not m:
    print("FAIL: не нашёл get_all")
    raise SystemExit(1)

OLD_BODY = m.group(1)

# Проверки
if "get_all batch" in OLD_BODY or "batch_size" in OLD_BODY:
    print("SKIP: get_all уже с батчами")
    raise SystemExit(0)

if "col.get(include=" not in OLD_BODY:
    print("FAIL: get_all не содержит col.get(include=...")
    print("=== OLD_BODY ===")
    print(OLD_BODY)
    raise SystemExit(1)

NEW_BODY = '''    def get_all(self, collection, batch_size=500):
        """V3.24.2 + V4.12: все документы коллекции в батчах (для BM25).
        Возвращает {"ids", "documents"}. Батчи 500, чтобы не крэшить Rust на >100k."""
        ids_all = []
        docs_all = []
        try:
            col = self.get_collection(collection)
            total = col.count()
            if total == 0:
                return {"ids": [], "documents": []}
            for offset in range(0, total, batch_size):
                try:
                    data = col.get(
                        include=["documents"],
                        limit=batch_size,
                        offset=offset,
                    )
                    ids_all.extend(data.get("ids", []))
                    docs_all.extend(data.get("documents", []))
                except Exception as e:
                    import traceback
                    print(f"  ⚠️ get_all({collection}) batch {offset}:{offset+batch_size} FAIL: {type(e).__name__}: {e}", flush=True)
                    print(traceback.format_exc(), flush=True)
            return {"ids": ids_all, "documents": docs_all}
        except Exception as e:
            print(f"  get_all({collection}): {e}")
            return {"ids": [], "documents": []}
'''

src_lf = src_lf.replace(OLD_BODY, NEW_BODY, 1)
PATH.write_text(src_lf, encoding="utf-8")
print(f"OK: {PATH} — get_all переписан (батчи 500)")