"""V4.3.1: rag.py — порог distance 0.4 -> 0.5 для bm25_only.
Проблема: русские книги (GOF) — dist 0.4-0.46 (paraphrase weak).
Фикс: relevant = distance < 0.5 (для bm25_only).
Идемпотентно. Бэкап: scripts/rag.py.bak.v431h
"""
import shutil
from pathlib import Path

RAG = Path("scripts/rag.py")
BAK = Path("scripts/rag.py.bak.v431h")

OLD = '''        relevant = [r for r in results if r["distance"] < 0.4]'''

NEW = '''        # V4.3.1: порог 0.4 -> 0.5 (русские книги: GOF, paraphrase weak)
        relevant = [r for r in results if r["distance"] < 0.5]'''


def main():
    if not RAG.exists():
        print(f"FAIL: {RAG} не найден")
        return 1
    src = RAG.read_text(encoding="utf-8")
    if "V4.3.1: порог 0.4 -> 0.5" in src:
        print("OK: V4.3.1 уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'relevant = [r for r in results if r[\"distance\"] < 0.4]'")
        print("Пришли: Select-String -Path .\\scripts\\rag.py -Pattern 'relevant =' -Context 0,1")
        return 2
    if not BAK.exists():
        shutil.copy2(RAG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    RAG.write_text(src, encoding="utf-8")
    print(f"OK: {RAG} обновлён (порог distance 0.5)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())