"""V4.3.1: knowledge_metrics.py — category_details (batch 500).
Проблема: col.get() без limit -> too many SQL variables (43261 ID).
Фикс: batch по 500 (ChromaDB).
Идемпотентно. Бэкап: scripts/knowledge_metrics.py.bak.v431
"""
import shutil
from pathlib import Path

KM = Path("scripts/knowledge_metrics.py")
BAK = Path("scripts/knowledge_metrics.py.bak.v431")

OLD = '''    def category_details(self, category):
        """Детали по категории."""
        collection = f"knowledge_{category}"
        try:
            col = self.vstore.get_collection(collection)
            data = col.get(include=["metadatas", "documents"])

            sources = {}
            for meta in data["metadatas"]:
                src = meta.get("source", "unknown")
                sources[src] = sources.get(src, 0) + 1

            return {
                "category": category,
                "total_chunks": len(data["ids"]),
                "sources": sources,
            }
        except Exception as e:
            return {"error": str(e)}
'''

NEW = '''    def category_details(self, category):
        """Детали по категории. V4.3.1: batch 500 (ChromaDB limit)."""
        collection = f"knowledge_{category}"
        try:
            col = self.vstore.get_collection(collection)
            # V4.3.1: batch по 500 (ChromaDB: too many SQL variables)
            batch_size = 500
            offset = 0
            sources = {}
            total = 0
            while True:
                data = col.get(include=["metadatas"], limit=batch_size, offset=offset)
                if not data or not data.get("ids"):
                    break
                for meta in data["metadatas"]:
                    src = meta.get("source", "unknown")
                    sources[src] = sources.get(src, 0) + 1
                total += len(data["ids"])
                if len(data["ids"]) < batch_size:
                    break
                offset += batch_size

            return {
                "category": category,
                "total_chunks": total,
                "sources": sources,
            }
        except Exception as e:
            return {"error": str(e)}
'''


def main():
    if not KM.exists():
        print(f"FAIL: {KM} не найден")
        return 1
    src = KM.read_text(encoding="utf-8")
    if "V4.3.1: batch 500" in src:
        print("OK: V4.3.1 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'category_details' блок")
        print("Пришли: Get-Content .\\scripts\\knowledge_metrics.py | Select-Object -Skip 158 -First 22")
        return 2
    if not BAK.exists():
        shutil.copy2(KM, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    KM.write_text(src, encoding="utf-8")
    print(f"OK: {KM} обновлён (batch 500)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())