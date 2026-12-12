"""V4.14c: удалить неправильно загруженные книги из general/coding (дубли в finance)."""
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from vector_store import VectorStore

ROOT = Path(".").resolve()
vs = VectorStore(ROOT)

# Книги, которые уже правильно загружены в finance, но остались в general/coding
WRONG = [
    {
        "collection": "knowledge_general",
        "source": "Advanced Macroeconomics -- David Romer -- McGraw-Hill advanced series in economics, New York, New York -- McGraw-Hill Companies -- isbn13 9780070536678 -- 22552bd94a65ed686aeb2e7650c2aaf2 -- Anna’s Archive.pdf",
    },
    {
        "collection": "knowledge_coding",
        "source": "Econometric Python_ Harnessing Data Science for Economic -- Hayden Van Der Post -- 2024 -- Independently Published -- f7aac94637d6e51ac593f20b779d309f -- Anna’s Archive.pdf",
    },
]

for w in WRONG:
    coll = w["collection"]
    src = w["source"]
    try:
        col = vs.get_collection(coll)
        # Найти id по source
        data = col.get(where={"source": src}, include=["metadatas"])
        ids = data.get("ids", [])
        if not ids:
            print(f"  SKIP {coll}: не найдено source={src[:60]}...")
            continue
        col.delete(ids=ids)
        print(f"  OK {coll}: удалено {len(ids)} chunks ({src[:60]}...)")
    except Exception as e:
        print(f"  FAIL {coll}: {e}")

print("\nГотово. Теперь /knowledge stats должен показать:")
print("  coding: ~547 500 (без Econometric)")
print("  finance: ~407 400 (Romer + Econometric уже там)")
print("  general: 5 (без Romer)")