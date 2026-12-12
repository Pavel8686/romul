"""Переиндексация ChromaDB с multilingual-e5-base (768 dim) из JSONL."""
import sys
import json
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import chromadb
import os
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

from transformers.utils import logging as _tf_logging
_tf_logging.disable_progress_bar()
_tf_logging.set_verbosity_error()

from sentence_transformers import SentenceTransformer

SRC_JSONL = Path("G:/Romul/data/vector_db_export.jsonl")
DST_PATH = Path("G:/Romul/data/vector_db_e5")
BATCH = 500
E5_PASSAGE = "passage: "

if not SRC_JSONL.exists():
    print(f"[FAIL] {SRC_JSONL} не найден")
    sys.exit(1)

print("Loading multilingual-e5-base...")
model = SentenceTransformer("G:/Romul/models/e5-base")
print("Dim:", model.get_embedding_dimension())

dst = chromadb.PersistentClient(path=str(DST_PATH))

# === RESUME_SKIP ===
existing_counts = {}
for _col in dst.list_collections():
    existing_counts[_col.name] = _col.count()
    print(f"[RESUME] {_col.name}: {_col.count()}")

existing_ids = set()
for _col_name, _cnt in existing_counts.items():
    if _cnt == 0:
        continue
    _col = dst.get_collection(_col_name)
    _off = 0
    while _off < _cnt:
        _b = _col.get(limit=1000, offset=_off, include=[])
        existing_ids.update(_b["ids"])
        _off += 1000
    print(f"[RESUME] {_col_name}: загружено {len(existing_ids)} id")

collections = {}
batches = {}

t0 = time.time()
processed = 0
total_expected = 1134372

with SRC_JSONL.open("r", encoding="utf-8") as f:
    for line in f:
        rec = json.loads(line)
        col_name = rec["collection"]
        if col_name not in collections:
            already = existing_counts.get(col_name, 0)
            if already > 0:
                print(f"RESUME {col_name}: пропуск delete ({already} есть)")
                collections[col_name] = dst.get_collection(col_name)
            else:
                collections[col_name] = dst.create_collection(
                    col_name, metadata={"hnsw:space": "cosine"}
                )
                print(f"NEW collection: {col_name}")
            batches[col_name] = {"ids": [], "docs": [], "metas": []}
        if rec["id"] in existing_ids:
            continue

        b = batches[col_name]
        b["ids"].append(rec["id"])
        b["docs"].append(rec["document"])
        b["metas"].append(rec["metadata"])

        if len(b["ids"]) >= BATCH:
            texts = [E5_PASSAGE + d for d in b["docs"]]
            embs = model.encode(texts, normalize_embeddings=True, batch_size=128)
            collections[col_name].add(
                ids=b["ids"], documents=b["docs"],
                metadatas=b["metas"], embeddings=embs.tolist()
            )
            processed += len(b["ids"])
            elapsed = time.time() - t0
            rate = processed / max(1, elapsed)
            eta = (total_expected - processed) / max(1, rate)
            print(f"{processed}/{total_expected} ({rate:.0f}/s, ETA {eta/3600:.1f}h, {col_name})")
            batches[col_name] = {"ids": [], "docs": [], "metas": []}

# Остатки
for col_name, b in batches.items():
    if b["ids"]:
        texts = [E5_PASSAGE + d for d in b["docs"]]
        embs = model.encode(texts, normalize_embeddings=True, batch_size=128)
        collections[col_name].add(
            ids=b["ids"], documents=b["docs"],
            metadatas=b["metas"], embeddings=embs.tolist()
        )
        processed += len(b["ids"])

print(f"\n[DONE] {processed} chunks in {time.time()-t0:.1f}s")