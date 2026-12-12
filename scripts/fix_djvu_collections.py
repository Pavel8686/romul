"""V4.15e2: переместить DJVU-книги в правильные коллекции (батчи в col.get)."""
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from vector_store import VectorStore
from knowledge_reader import KnowledgeReader

ROOT = Path(".").resolve()
vs = VectorStore(ROOT)
reader = KnowledgeReader(ROOT)

BOOKS = [
    ("Makroekonomika_Matveeva", "knowledge_finance"),
    ("Разработка веб-приложений с использованием Фласк", "knowledge_coding"),
    ("Квантовая химия и квантовые вычисления", "knowledge_coding"),
    ("Разработка кроссплатформенных мобильных", "knowledge_coding"),
]

BATCH = 500


def find_djvu(stem_part):
    djvu_dir = ROOT / "data" / "inbox" / "djvu"
    for p in djvu_dir.glob("*.djvu"):
        if stem_part.lower() in p.stem.lower():
            return p
    return None


def remove_from_collections(stem_part):
    removed = 0
    for coll in ["knowledge_general", "knowledge_coding", "knowledge_finance"]:
        try:
            col = vs.get_collection(coll)
            total = col.count()
            if total == 0:
                continue
            offset = 0
            ids_to_delete = []
            while offset < total:
                data = col.get(include=["metadatas"], limit=BATCH, offset=offset)
                batch_ids = data.get("ids", [])
                batch_mds = data.get("metadatas", [])
                if not batch_ids:
                    break
                for i, md in enumerate(batch_mds):
                    if md and "source" in md and stem_part.lower() in str(md["source"]).lower():
                        ids_to_delete.append(batch_ids[i])
                offset += BATCH
            if ids_to_delete:
                for start in range(0, len(ids_to_delete), BATCH):
                    col.delete(ids=ids_to_delete[start:start+BATCH])
                print(f"  удалено из {coll}: {len(ids_to_delete)}")
                removed += len(ids_to_delete)
        except Exception as e:
            print(f"  WARN {coll}: {e}")
    return removed


for stem, target in BOOKS:
    print(f"\n=== {stem[:60]} -> {target} ===")
    djvu = find_djvu(stem)
    if not djvu:
        print(f"  SKIP: DJVU не найден")
        continue
    remove_from_collections(stem)
    try:
        result = reader.ingest(djvu, topic=target.replace("knowledge_", ""), source_name=djvu.stem)
        if result:
            print(f"  OK: {target}: {result.get('chunks', 0)} chunks")
        else:
            print(f"  FAIL ingest")
    except Exception as e:
        print(f"  FAIL ingest: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()