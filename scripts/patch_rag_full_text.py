"""V4.0.2: добавить full_text в citations (rag.py), чтобы Saiga получал полный chunk.
Идемпотентно. Бэкап: scripts/rag.py.bak.v4.fulltext
"""
import shutil
from pathlib import Path

RAG = Path("scripts/rag.py")
BAK = Path("scripts/rag.py.bak.v4.fulltext")

OLD = '''        citations = []
        for r in results:
            citations.append({
                "source": r["metadata"].get("source", "unknown"),
                "chunk_index": r["metadata"].get("chunk_index", -1),
                "page": r["metadata"].get("page"),
                "distance": r["distance"],
                "text": r["document"][:300] + ("..." if len(r["document"]) > 300 else ""),
            })
'''

NEW = '''        citations = []
        for r in results:
            citations.append({
                "source": r["metadata"].get("source", "unknown"),
                "chunk_index": r["metadata"].get("chunk_index", -1),
                "page": r["metadata"].get("page"),
                "distance": r["distance"],
                "text": r["document"][:300] + ("..." if len(r["document"]) > 300 else ""),
                # V4.0.2: полный текст chunk для /ask --llm (Saiga-пересказ)
                "full_text": r["document"],
            })
'''

def main():
    if not RAG.exists():
        print(f"FAIL: {RAG} не найден")
        return 1
    src = RAG.read_text(encoding="utf-8")

    if '"full_text"' in src:
        print("OK: full_text уже есть в citations")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл блок citations.append({...})")
        print("Пришли: Select-String -Path .\\scripts\\rag.py -Pattern 'citations' -Context 2,10")
        return 2

    if not BAK.exists():
        shutil.copy2(RAG, BAK)
        print(f"Бэкап: {BAK}")

    src = src.replace(OLD, NEW, 1)
    RAG.write_text(src, encoding="utf-8")
    print(f"OK: {RAG} обновлён (full_text в citations)")
    print("\nПроверка: python -m py_compile .\\scripts\\rag.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())