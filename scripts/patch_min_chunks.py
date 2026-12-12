"""V4.3.1: rag.py — min_chunks 3 -> 2 (для coding).
Идемпотентно. Бэкап: scripts/rag.py.bak.v431c
"""
import shutil
from pathlib import Path

RAG = Path("scripts/rag.py")
BAK = Path("scripts/rag.py.bak.v431c")

OLD = "        self.min_chunks = 3"
NEW = "        self.min_chunks = 2  # V4.3.1: 3 -> 2 (coding: 2 chunks = ответ)"


def main():
    if not RAG.exists():
        print(f"FAIL: {RAG} не найден")
        return 1
    src = RAG.read_text(encoding="utf-8")
    if "V4.3.1: 3 -> 2" in src:
        print("OK: V4.3.1 (min_chunks) уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл 'self.min_chunks = 3'")
        return 2
    if not BAK.exists():
        shutil.copy2(RAG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    RAG.write_text(src, encoding="utf-8")
    print(f"OK: {RAG} обновлён (min_chunks = 2)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())