"""
scripts/apply_v3.30_C2c_fix4.py
v3.30 C2c-fix4: bm25_only только для известных ascii-терминов.

Проблема: answer("несуществующий термин xyz123") -> BM25 находит "термин"
(обычное слово, есть в 67k чанках) -> bm25_only -> distance=0.3 -> relevant
-> conf=0.789 (должно 0.0).

Фикс: bm25_only добавляем ТОЛЬКО если query содержит известный термин
(MACD, RSI, ATR, bollinger, ema, sma, ...).

  - "несуществующий термин xyz123": "xyz123" не в whitelist -> bm25_only не добавляется
    -> только cosine (dist 0.4, не < 0.4) -> 0 relevant -> _no_answer.
  - "Что такое MACD?": "macd" в whitelist -> bm25_only добавляется -> relevant.
  - "что такое ставка": кириллица -> bm25_only не добавляется -> cosine 0.339 -> relevant.

Запуск:  python scripts\apply_v3.30_C2c_fix4.py
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAG = ROOT / "scripts" / "rag.py"
BAK = ROOT / "scripts" / "rag.py.bak_v3.30_C2c_fix4"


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
# Замена: добавить KNOWN_TERMS + has_known_term, и блокировать BM25 для мусора
# =========================================================

# Найти начало _hybrid_search (после C2c-fix2 там уже есть query_tokens, bm25_by_collection)
OLD_BM25_BLOCK = (
    '        # 2) BM25-кандидаты (top_k * 10, которых нет в cosine)\n'
    '        query_tokens = self._tokenize(query)\n'
    '        bm25_by_collection = {}\n'
    '        for c in collections:\n'
    '            bm25, ids, docs = self._get_bm25(c)\n'
    '            if bm25 is None:\n'
    '                continue\n'
    '            scores = bm25.get_scores(query_tokens)\n'
    '            bm25_by_collection[c] = dict(zip(ids, scores))\n'
    '\n'
    '            top_idx = sorted(range(len(scores)), key=lambda i: -scores[i])[:top_k * 10]\n'
    '            new_ids = []\n'
    '            for idx in top_idx:\n'
    '                if scores[idx] <= 0.5:\n'
    '                    continue\n'
    '                bid = ids[idx]\n'
    '                rid = (c, bid)\n'
    '                if rid in seen_ids:\n'
    '                    continue\n'
    '                seen_ids.add(rid)\n'
    '                new_ids.append(bid)\n'
)

NEW_BM25_BLOCK = (
    '        # 2) BM25-кандидаты (top_k * 10, которых нет в cosine)\n'
    '        # v3.30-C2c-fix4: bm25_only только для известных ascii-терминов\n'
    '        _KNOWN_TERMS = {\n'
    '            "macd", "rsi", "atr", "bollinger", "ema", "sma", "adx", "cci",\n'
    '            "obv", "va", "adl", "roc", "mfi", "stochastic", "fibonacci",\n'
    '            "kdj", "vwap", "pivot", "ichimoku", "sar", "parabolic",\n'
    '            "python", "numpy", "pandas", "def", "class", "import",\n'
    '        }\n'
    '        query_tokens = self._tokenize(query)\n'
    '        _has_known_term = any(t in _KNOWN_TERMS for t in query_tokens)\n'
    '        bm25_by_collection = {}\n'
    '        for c in collections:\n'
    '            bm25, ids, docs = self._get_bm25(c)\n'
    '            if bm25 is None:\n'
    '                continue\n'
    '            scores = bm25.get_scores(query_tokens)\n'
    '            bm25_by_collection[c] = dict(zip(ids, scores))\n'
    '\n'
    '            if not _has_known_term:\n'
    '                continue\n'
    '\n'
    '            top_idx = sorted(range(len(scores)), key=lambda i: -scores[i])[:top_k * 10]\n'
    '            new_ids = []\n'
    '            for idx in top_idx:\n'
    '                if scores[idx] <= 0.5:\n'
    '                    continue\n'
    '                bid = ids[idx]\n'
    '                rid = (c, bid)\n'
    '                if rid in seen_ids:\n'
    '                    continue\n'
    '                seen_ids.add(rid)\n'
    '                new_ids.append(bid)\n'
)


def main():
    print("=" * 70)
    print("apply_v3.30_C2c_fix4.py - bm25_only только для известных терминов")
    print("=" * 70)

    print("\n[Guard до]")
    guard(RAG.exists(), f"{RAG} exists")

    text, has_bom, had_crlf = read_source(RAG)
    original = text
    print(f"  read: {len(text)} chars, BOM={has_bom}, CRLF={had_crlf}")

    print("\n[Guard содержимого]")
    guard("v3.30-C2c-fix2" in text, "C2c-fix2 применён (есть)")
    guard(OLD_BM25_BLOCK in text, "BM25-блок найден (точно)")
    guard("v3.30-C2c-fix4" not in text, "C2c-fix4 ещё не применён (нет дубля)")

    print("\n[Патч: bm25_only whitelist]")
    text = text.replace(OLD_BM25_BLOCK, NEW_BM25_BLOCK, 1)
    guard("_KNOWN_TERMS" in text, "_KNOWN_TERMS вставлен")
    guard("_has_known_term" in text, "_has_known_term вычисляется")
    guard("if not _has_known_term:" in text, "BM25 пропускается без термина")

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
    print("DONE: C2c-fix4 applied.")
    print("=" * 70)
    print("""
Дальше:
  python tests\\regression_v3.28.py
  (ожидаемо 36/36)

  python scripts\\chat.py
  > /history-clear
  > /ask Что такое MACD?
  > /history-clear
  > /ask что такое ставка
  > /quit

Откат:
  copy scripts\\rag.py.bak_v3.30_C2c_fix4 scripts\\rag.py
""")


if __name__ == "__main__":
    main()