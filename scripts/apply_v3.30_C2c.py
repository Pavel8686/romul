"""
scripts/apply_v3.30_C2c.py
v3.30 C2c: только _hybrid_search (без answer()).

- BM25-кандидаты (top_k * 10).
- alpha=0.0 для ascii-токенов (MACD/RSI/ATR) -> только BM25.
- Для bm25_only: distance = 1 - hybrid (relevant = dist < 0.4).
- Для cosine: distance НЕ меняется (ставка работает).

Запуск:  python scripts\apply_v3.30_C2c.py
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAG = ROOT / "scripts" / "rag.py"
BAK = ROOT / "scripts" / "rag.py.bak_v3.30_C2c"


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


OLD_HYBRID = (
    '    def _hybrid_search(self, query, collections, top_k):\n'
    '        """Гибрид BM25 + cosine. score = alpha*cosine + (1-alpha)*bm25_norm."""\n'
    '        candidates = []\n'
    '        for c in collections:\n'
    '            try:\n'
    '                for r in self.vstore.search(query, n_results=top_k * 3, collection=c):\n'
    '                    r["collection"] = c\n'
    '                    candidates.append(r)\n'
    '            except Exception as e:\n'
    '                print(f"  Ошибка cosine в {c}: {e}")\n'
    '\n'
    '        if not candidates:\n'
    '            return []\n'
    '\n'
    '        query_tokens = self._tokenize(query)\n'
    '        bm25_by_collection = {}\n'
    '        for c in collections:\n'
    '            bm25, ids, docs = self._get_bm25(c)\n'
    '            if bm25 is not None:\n'
    '                scores = bm25.get_scores(query_tokens)\n'
    '                bm25_by_collection[c] = dict(zip(ids, scores))\n'
    '\n'
    '        bm25_raw = []\n'
    '        for r in candidates:\n'
    '            c = r["collection"]\n'
    '            bm25_score = 0.0\n'
    '            if c in bm25_by_collection:\n'
    '                bm25_score = bm25_by_collection[c].get(r.get("id"), 0.0)\n'
    '            r["bm25_score"] = float(bm25_score)\n'
    '            bm25_raw.append(r["bm25_score"])\n'
    '\n'
    '        if bm25_raw:\n'
    '            mn, mx = min(bm25_raw), max(bm25_raw)\n'
    '            span = (mx - mn) if (mx - mn) > 1e-9 else 1.0\n'
    '        else:\n'
    '            mn, span = 0.0, 1.0\n'
    '\n'
    '        for r in candidates:\n'
    '            cosine_sim = max(0.0, 1.0 - r["distance"])\n'
    '            bm25_norm = (r["bm25_score"] - mn) / span\n'
    '            r["hybrid_score"] = self.hybrid_alpha * cosine_sim + (1 - self.hybrid_alpha) * bm25_norm\n'
    '\n'
    '        candidates.sort(key=lambda x: x["hybrid_score"], reverse=True)\n'
    '        return candidates[:top_k]\n'
)

NEW_HYBRID = (
    '    def _hybrid_search(self, query, collections, top_k):\n'
    '        """Гибрид BM25 + cosine (v3.30-C2c).\n'
    '\n'
    '        - BM25-кандидаты (top_k * 10).\n'
    '        - alpha=0.0 для ascii-токенов (MACD/RSI/ATR) -> только BM25.\n'
    '        - Для bm25_only: distance = 1 - bm25_norm (relevant = dist < 0.4).\n'
    '        - Для cosine: distance НЕ меняется (ставка работает).\n'
    '        """\n'
    '        candidates = []\n'
    '        seen_ids = set()\n'
    '\n'
    '        # 1) cosine-кандидаты\n'
    '        for c in collections:\n'
    '            try:\n'
    '                for r in self.vstore.search(query, n_results=top_k * 3, collection=c):\n'
    '                    rid = (c, r.get("id"))\n'
    '                    if rid in seen_ids:\n'
    '                        continue\n'
    '                    seen_ids.add(rid)\n'
    '                    r["collection"] = c\n'
    '                    candidates.append(r)\n'
    '            except Exception as e:\n'
    '                print(f"  Ошибка cosine в {c}: {e}")\n'
    '\n'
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
    '                if scores[idx] <= 0:\n'
    '                    continue\n'
    '                bid = ids[idx]\n'
    '                rid = (c, bid)\n'
    '                if rid in seen_ids:\n'
    '                    continue\n'
    '                seen_ids.add(rid)\n'
    '                new_ids.append(bid)\n'
    '\n'
    '            if new_ids:\n'
    '                try:\n'
    '                    col = self.vstore.get_collection(c)\n'
    '                    got = col.get(ids=new_ids, include=["documents", "metadatas"])\n'
    '                    got_ids = got.get("ids", [])\n'
    '                    got_docs = got.get("documents", [])\n'
    '                    got_metas = got.get("metadatas", [])\n'
                 for j, bid in enumerate(got_ids):
                        doc_text = got_docs[j] if j < len(got_docs) else ""
                        candidates.append({
                            "id": bid,
                            "document": doc_text,
                            "text": doc_text,
                            "metadata": got_metas[j] if j < len(got_metas) else {},
                            "distance": 1.0,
                            "collection": c,
                            "bm25_only": True,
                        })
    '                except Exception as e:\n'
    '                    print(f"  Ошибка get BM25-кандидатов в {c}: {e}")\n'
    '\n'
    '        if not candidates:\n'
    '            return []\n'
    '\n'
    '        # 3) BM25 raw scores\n'
    '        bm25_raw = []\n'
    '        for r in candidates:\n'
    '            c = r["collection"]\n'
    '            bm25_score = 0.0\n'
    '            if c in bm25_by_collection:\n'
    '                bm25_score = bm25_by_collection[c].get(r.get("id"), 0.0)\n'
    '            r["bm25_score"] = float(bm25_score)\n'
    '            bm25_raw.append(r["bm25_score"])\n'
    '\n'
    '        if bm25_raw:\n'
    '            mn, mx = min(bm25_raw), max(bm25_raw)\n'
    '            span = (mx - mn) if (mx - mn) > 1e-9 else 1.0\n'
    '        else:\n'
    '            mn, span = 0.0, 1.0\n'
    '\n'
    '        # 4) alpha: ascii-токены -> 0.0 (только BM25)\n'
    '        alpha = self.hybrid_alpha\n'
    '        ascii_tokens = [t for t in query_tokens if t.isascii() and len(t) <= 10]\n'
    '        if ascii_tokens:\n'
    '            alpha = 0.0\n'
    '\n'
    '        # 5) hybrid_score + distance (cosine НЕ трогаем, bm25_only -> 1-hybrid)\n'
    '        for r in candidates:\n'
    '            bm25_norm = (r["bm25_score"] - mn) / span\n'
    '            if r.get("bm25_only"):\n'
    '                r["hybrid_score"] = (1 - alpha) * bm25_norm\n'
    '                r["distance"] = max(0.0, 1.0 - r["hybrid_score"])\n'
    '            else:\n'
    '                cosine_sim = max(0.0, 1.0 - r["distance"])\n'
    '                r["hybrid_score"] = alpha * cosine_sim + (1 - alpha) * bm25_norm\n'
    '\n'
    '        candidates.sort(key=lambda x: x["hybrid_score"], reverse=True)\n'
    '        return candidates[:top_k]\n'
)


def main():
    print("=" * 70)
    print("apply_v3.30_C2c.py - только _hybrid_search (C2c)")
    print("=" * 70)

    print("\n[Guard до]")
    guard(RAG.exists(), f"{RAG} exists")

    text, has_bom, had_crlf = read_source(RAG)
    original = text
    print(f"  read: {len(text)} chars, BOM={has_bom}, CRLF={had_crlf}")

    print("\n[Guard содержимого]")
    guard("def _hybrid_search(self, query, collections, top_k):" in text, "_hybrid_search присутствует")
    guard(OLD_HYBRID in text, "старый _hybrid_search найден (точно)")
    guard("v3.30-C2c" not in text, "C2c ещё не применён (нет дубля)")
    guard('relevant = [r for r in results if r["distance"] < 0.4]' in text,
          "answer() с relevant по distance (не трогаем)")

    print("\n[Патч: _hybrid_search]")
    text = text.replace(OLD_HYBRID, NEW_HYBRID, 1)
    guard("v3.30-C2c" in text, "_hybrid_search: C2c вставлен")
    guard("bm25_only" in text, "BM25-кандидаты добавлены")
    guard("alpha = 0.0" in text, "alpha=0.0 для ascii-токенов")
    guard('r["distance"] = max(0.0, 1.0 - r["hybrid_score"])' in text,
          "bm25_only: distance = 1 - hybrid")
    guard('relevant = [r for r in results if r["distance"] < 0.4]' in text,
          "answer() не тронут")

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
    print("DONE: C2c applied.")
    print("=" * 70)
    print("""
Дальше:
  python scripts\\chat.py
  > /history-clear
  > /ask Что такое MACD?
  > /history-clear
  > /ask Что такое RSI?
  > /history-clear
  > /ask что такое ставка
  > /quit

Ожидаемо:
  - MACD/RSI -> книга ТА (dist < 0.4, confidence > 0.5)
  - ставка -> ar_*, dist=0.339, confidence=0.53 (как было)

Откат:
  copy scripts\\rag.py.bak_v3.30_C2c scripts\\rag.py
""")


if __name__ == "__main__":
    main()