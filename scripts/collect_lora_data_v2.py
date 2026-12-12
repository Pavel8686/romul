"""
collect_lora_data_v2.py
V3.10.6 — Сбор данных для LoRA отдельно по категориям.
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore


def collect_from_collection(vstore, collection, limit=500, max_length=2000):
    """Собирает тексты из коллекции."""
    try:
        col = vstore.get_collection(collection)
        count = col.count()
        if count == 0:
            return []

        data = col.get(include=["documents"], limit=limit)
        texts = data.get("documents", [])

        # Обрезаем длинные
        result = []
        for t in texts:
            if t and len(t) > 100:
                result.append(t[:max_length])

        return result
    except Exception as e:
        print(f"  Ошибка {collection}: {e}")
        return []


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    vstore = VectorStore(root)

    print("=" * 60)
    print("Сбор данных для LoRA (по категориям)")
    print("=" * 60)

    # 1. Финансы
    print("\n--- finance ---")
    finance = collect_from_collection(vstore, "knowledge_finance", limit=1000)
    print(f"  Собрано: {len(finance)}")

    # 2. Python
    print("\n--- coding ---")
    coding = collect_from_collection(vstore, "knowledge_coding", limit=1000)
    print(f"  Собрано: {len(coding)}")

    # 3. Общие (для контекста)
    print("\n--- general ---")
    general = collect_from_collection(vstore, "knowledge_general", limit=200)
    print(f"  Собрано: {len(general)}")

    # Сохраняем
    data_dir = root / "data"
    data_dir.mkdir(exist_ok=True)

    with open(data_dir / "lora_finance.json", "w", encoding="utf-8") as f:
        json.dump(finance, f, ensure_ascii=False)

    with open(data_dir / "lora_python.json", "w", encoding="utf-8") as f:
        json.dump(coding, f, ensure_ascii=False)

    with open(data_dir / "lora_general.json", "w", encoding="utf-8") as f:
        json.dump(general, f, ensure_ascii=False)

    print(f"\nСохранено:")
    print(f"  data/lora_finance.json ({len(finance)} текстов)")
    print(f"  data/lora_python.json ({len(coding)} текстов)")
    print(f"  data/lora_general.json ({len(general)} текстов)")
    print("=" * 60)