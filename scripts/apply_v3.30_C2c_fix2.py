"""
scripts/apply_v3.30_C2c_fix2.py
v3.30 C2c-fix2: отсечь мусорные BM25-кандидаты.

Проблема: xyz123 -> BM25 находит случайный чанк (bm25_score ~0.001),
bm25_norm=1.0 -> distance=0.0 -> relevant -> conf=0.789 (должно быть _no_answer).

Фиксы:
1. BM25-кандидаты: только score > 0.5 (не > 0).
2. bm25_only: distance = 1 - hybrid, но если hybrid < 0.5 -> distance = 1.0.

Запуск:  python scripts\apply_v3.30_C2c_fix2.py
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAG = ROOT / "scripts" / "rag.py"
BAK = ROOT / "scripts" / "rag.py.bak_v3.30_C2c_fix2"


def read_source(path):
    raw = path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    had_crlf = "\r\n" in text
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text, has_bom, had_crlf


def write_source(path, text, has_bom, had_crlf):
    if had_crlf:
        text = text.replace("\n", "\r\n")
    data = text.encode("utf-8")
    if has_bom:
        data = b"\xef\xbb\xbf" + data
    path.write_bytes(data)


def guard(cond, msg):
    if not cond:
        print(f"  X GUARD: {msg}")
        sys.exit(1)
    print(f"  OK {msg}")


def restore():
    if BAK.exists():
        shutil.copy2(BAK, RAG)
        print(f"  rollback {RAG.name}")


# =========================================================
# Замена 1: BM25-кандидаты — score > 0.5 (не > 0)
# =========================================================

OLD_BM25_FILTER = (
    '            top_idx = sorted(range(len(scores)), key=lambda i: -scores[i])[:top_k * 10]\n'
    '            new_ids = []\n'
    '            for idx in top_idx:\n'
    '                if scores[idx] <= 0:\n'
    '                    continue\n'
)

NEW_BM25_FILTER = (
    '            top_idx = sorted(range(len(scores)), key=lambda i: -scores[i])[:top_k * 10]\n'
    '            new_ids = []\n'
    '            for idx in top_idx:\n'
    '                if scores[idx] <= 0.5:\n'
    '                    continue\n'
)


# =========================================================
# Замена 2: bm25_only distance = 1 - hybrid, но hybrid < 0.5 -> 1.0
# =========================================================

OLD_BM25_DIST = (
    '        for r in candidates:\n'
    '            bm25_norm = (r["bm25_score"] - mn) / span\n'
    '            if r.get("bm25_only"):\n'
    '                r["hybrid_score"] = (1 - alpha) * bm25_norm\n'
    '                r["distance"] = max(0.0, 1.0 - r["hybrid_score"])\n'
    '            else:\n'
    '                cosine_sim = max(0.0, 1.0 - r["distance"])\n'
    '                r["hybrid_score"] = alpha * cosine_sim + (1 - alpha) * bm25_norm\n'
)

NEW_BM25_DIST = (
    '        for r in candidates:\n'
    '            bm25_norm = (r["bm25_score"] - mn) / span\n'
    '            if r.get("bm25_only"):\n'
    '                r["hybrid_score"] = (1 - alpha) * bm25_norm\n'
    '                # v3.30-C2c-fix2: мусорные BM25 (hybrid < 0.5) -> distance=1.0\n'
    '                if r["hybrid_score"] >= 0.5:\n'
    '                    r["distance"] = max(0.0, 1.0 - r["hybrid_score"])\n'
    '                else:\n'
    '                    r["distance"] = 1.0\n'
    '            else:\n'
    '                cosine_sim = max(0.0, 1.0 - r["distance"])\n'
    '                r["hybrid_score"] = alpha * cosine_sim + (1 - alpha) * bm25_norm\n'
)


def main():
    print("=" * 70)
    print("apply_v3.30_C2c_fix2.py - отсечь мусорные BM25-кандидаты")
    print("=" * 70)

    print("\n[Guard до]")
    guard(RAG.exists(), f"{RAG} exists")

    text, has_bom, had_crlf = read_source(RAG)
    original = text
    print(f"  read: {len(text)} chars, BOM={has_bom}, CRLF={had_crlf}")

    print("\n[Guard содержимого]")
    guard("v3.30-C2c" in text, "C2c применён (есть)")
    guard("v3.30-C2c-fix" in text, "C2c-fix применён (есть)")
    guard(OLD_BM25_FILTER in text, "BM25 filter (score <= 0) найден")
    guard(OLD_BM25_DIST in text, "bm25_only distance найден")
    guard("v3.30-C2c-fix2" not in text, "C2c-fix2 ещё не применён (нет дубля)")

    print("\n[Патч 1: BM25 filter score > 0.5]")
    text = text.replace(OLD_BM25_FILTER, NEW_BM25_FILTER, 1)
    guard("if scores[idx] <= 0.5:" in text, "BM25 filter: score > 0.5")

    print("\n[Патч 2: bm25_only distance для мусора]")
    text = text.replace(OLD_BM25_DIST, NEW_BM25_DIST, 1)
    guard('if r["hybrid_score"] >= 0.5:' in text, "bm25_only: hybrid < 0.5 -> distance=1.0")

    print("\n[Проверка ast.parse]")
    try:
        ast.parse(text)
        print("  OK ast.parse")
    except SyntaxError as e:
        print(f"  X SyntaxError: {e}")
        restore()
        sys.exit(1)

    shutil.copy2(RAG, BAK)
    print(f"\n[Backup] OK {BAK.name}")

    write_source(RAG, text, has_bom, had_crlf)
    print(f"  OK written {RAG.name}: {len(original)} -> {len(text)} chars (CRLF={had_crlf})")

    print("\n" + "=" * 70)
    print("DONE: C2c-fix2 applied.")
    print("=" * 70)
    print("""
Дальше:
  python tests\\regression_v3.28.py

Ожидаемо: 36/36 (xyz123 -> _no_answer).

  python scripts\\chat.py
  > /history-clear
  > /ask Что такое MACD?
  > /history-clear
  > /ask что такое ставка
  > /quit

Ожидаемо:
  - MACD -> книга ТА (dist < 0.4, confidence > 0.5)
  - ставка -> ar_2012, dist=0.339, confidence=0.53 (как было)

Откат:
  copy scripts\\rag.py.bak_v3.30_C2c_fix2 scripts\\rag.py
""")


if __name__ == "__main__":
    main()