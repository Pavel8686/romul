import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))
from vector_store import VectorStore

v = VectorStore()
col = v.get_collection("unknown_memory")
data = col.get()
ids = data["ids"]
metas = data["metadatas"]
docs = data["documents"]

# Сбросить только осмысленные (не команды, не smalltalk)
SKIP = {"version", "ls containers\\interface", "как дела", "какие новости в мире"}
reset = 0
for i, (id_, doc, m) in enumerate(zip(ids, docs, metas)):
    if m and m.get("status") == "discarded":
        text = (doc or "").lower().strip()
        if text in SKIP:
            continue
        m["status"] = "pending"
        m["retries"] = 0
        reset += 1

if reset > 0:
    col.update(ids=ids, metadatas=metas)
print(f"reset to pending: {reset}")
