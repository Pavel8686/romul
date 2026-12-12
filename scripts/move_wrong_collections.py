"""V4.14g: переместить 9+6 книг в правильные коллекции (finance <-> coding)."""
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from vector_store import VectorStore
from knowledge_reader import KnowledgeReader

ROOT = Path(".").resolve()
vs = VectorStore(ROOT)
reader = KnowledgeReader(ROOT)

# Книги, которые должны быть в finance, но в coding (или general)
FINANCE = [
    "Makkonell_Ekonomix_1",
    "Makkonell_Ekonomix_2",
    "Makroekonomika_Agapova_Seregina",
    "Pindai_774_k_Mikroekonomika",
    "Аналитические методы принятия решений в институциональной",
    "Исследование различий в темпах экономического роста",
    "Конкурентоспособность России в 90-е годы",
    "Практикум по математической статистике",
    "Экономические циклы в промышленном производстве",
]

# Книги, которые должны быть в coding, но в finance
CODING = [
    "Practical Programming_ An Introduction to Computer Science",
    "Principles of programming languages",
    "Programming Machine Learning",
    "Библиотека Keras",
    "Мультиагентное обучение с подкреплением",
    "Простой Pytрon просто с ноля",
]

# Ищем PDF в scans/processed/ (архив) или books/
def find_pdf(stem_part):
    """Найти PDF по части имени (stem)."""
    for base in [ROOT / "data" / "inbox" / "scans" / "processed",
                 ROOT / "data" / "inbox" / "processed",
                 ROOT / "data" / "inbox" / "books"]:
        if not base.exists():
            continue
        for p in base.rglob("*.pdf"):
            if stem_part.lower() in p.stem.lower():
                return p
    return None


def move_book(stem_part, target_coll):
    pdf = find_pdf(stem_part)
    if not pdf:
        print(f"  SKIP {stem_part[:50]}: PDF не найден")
        return False

    # 1. Удалить из всех коллекций, где есть source (по stem)
    for coll in ["knowledge_general", "knowledge_coding", "knowledge_finance"]:
        try:
            col = vs.get_collection(coll)
            data = col.get(include=["metadatas"])
            ids_to_delete = []
            for i, md in enumerate(data.get("metadatas", [])):
                if md and "source" in md and stem_part.lower() in str(md["source"]).lower():
                    ids_to_delete.append(data["ids"][i])
            if ids_to_delete:
                # Батчами по 500
                for start in range(0, len(ids_to_delete), 500):
                    col.delete(ids=ids_to_delete[start:start+500])
                print(f"  удалено из {coll}: {len(ids_to_delete)}")
        except Exception as e:
            pass

    # 2. Загрузить в target_coll (через reader.ingest)
    try:
        result = reader.ingest(pdf, topic=target_coll.replace("knowledge_", ""), source_name=pdf.stem)
        if result:
            print(f"  OK {stem_part[:50]} -> {target_coll}: {result.get('chunks', 0)} chunks")
            return True
        else:
            print(f"  FAIL ingest {stem_part[:50]}")
            return False
    except Exception as e:
        print(f"  FAIL {stem_part[:50]}: {e}")
        return False


print("=== FINANCE (из coding/general -> finance) ===")
for stem in FINANCE:
    move_book(stem, "knowledge_finance")

print("\n=== CODING (из finance -> coding) ===")
for stem in CODING:
    move_book(stem, "knowledge_coding")