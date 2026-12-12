"""
scripts/apply_v3.30_C2b.py
v3.30 C2b: фикс hybrid (BM25-кандидаты + адаптивный alpha + relevant по hybrid_score).

Две замены в scripts/rag.py:
1. _hybrid_search: добавить BM25-кандидатов + адаптивный alpha для ascii-токенов.
   r["distance"] НЕ меняем (чтобы не сломать ставку).
2. answer(): relevant по hybrid_score > 0.6 (для hybrid), по distance < 0.4 (cosine).

Запуск:  python scripts\apply_v3.30_C2b.py
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAG = ROOT / "scripts" / "rag.py"
BAK = ROOT / "scripts" / "rag.py.bak_v3.30_C2b"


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
# Замена 1: _hybrid_search (старый -> C2b)
# =========================================================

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
    '        """Гибрид BM25 + cosine (v3.30-C2b).\n'
    '\n'
    '        - Добавляет BM25-кандидатов (не только фильтрует cosine-топ).\n'
    '        - Адаптивный alpha: если в query есть ascii-токен -> alpha=0.3.\n'
    '        - r["distance"] НЕ меняется; relevant считается по hybrid_score в answer().\n'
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
    '        # 2) BM25-кандидаты (топ-N, которых нет в cosine)\n'
    '        query_tokens = self._tokenize(query)\n'
    '        bm25_by_collection = {}\n'
    '        for c in collections:\n'
    '            bm25, ids, docs = self._get_bm25(c)\n'
    '            if bm25 is None:\n'
    '                continue\n'
    '            scores = bm25.get_scores(query_tokens)\n'
    '            bm25_by_collection[c] = dict(zip(ids, scores))\n'
    '\n'
    '            top_idx = sorted(range(len(scores)), key=lambda i: -scores[i])[:top_k * 3]\n'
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
    '                    for j, bid in enumerate(got_ids):\n'
    '                        candidates.append({\n'
    '                            "id": bid,\n'
    '                            "text": got_docs[j] if j < len(got_docs) else "",\n'
    '                            "metadata": got_metas[j] if j < len(got_metas) else {},\n'
    '                            "distance": 1.0,\n'
    '                            "collection": c,\n'
    '                            "bm25_only": True,\n'
    '                        })\n'
    '                except Exception as e:\n'
    '                    print(f"  Ошибка get BM25-кандидатов в {c}: {e}")\n'
    '\n'
    '        if not candidates:\n'
    '            return []\n'
    '\n'
    '        # 3) BM25 raw scores для нормализации\n'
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
    '        # 4) Адаптивный alpha: если в query есть ascii-токен -> 0.3\n'
    '        alpha = self.hybrid_alpha\n'
    '        ascii_tokens = [t for t in query_tokens if t.isascii() and len(t) <= 10]\n'
    '        if ascii_tokens:\n'
    '            alpha = 0.3\n'
    '\n'
    '        # 5) hybrid_score (r["distance"] НЕ меняем)\n'
    '        for r in candidates:\n'
    '            cosine_sim = 0.0 if r.get("bm25_only") else max(0.0, 1.0 - r["distance"])\n'
    '            bm25_norm = (r["bm25_score"] - mn) / span\n'
    '            r["hybrid_score"] = alpha * cosine_sim + (1 - alpha) * bm25_norm\n'
    '\n'
    '        candidates.sort(key=lambda x: x["hybrid_score"], reverse=True)\n'
    '        return candidates[:top_k]\n'
)


# =========================================================
# Замена 2: answer() -> relevant по hybrid_score
# =========================================================

OLD_RELEVANT = (
    '        # V3.25.1: явный отказ, если < min_chunks\n'
    '        # V3.25.1b: явный отказ, если мало РЕЛЕВАНТНЫХ фрагментов (distance < 0.4)\n'
    '        relevant = [r for r in results if r["distance"] < 0.4]\n'
    '        if len(relevant) < self.min_chunks:\n'
    '            return self._no_answer(\n'
    '                query,\n'
    '                f"Слишком мало релевантных фрагментов ({len(relevant)} < {self.min_chunks}, "\n'
    '                f"distances: {[round(r[\'distance\'], 2) for r in results[:3]]}).",\n'
    '                partial_results=results,\n'
    '                search_query=search_query,\n'
    '                used_history=used_history,\n'
    '            )\n'
)

NEW_RELEVANT = (
    '        # V3.25.1: явный отказ, если < min_chunks\n'
    '        # V3.30-C2b: hybrid — relevant по hybrid_score > 0.6\n'
    '        if self.use_hybrid and _HAS_BM25:\n'
    '            relevant = [r for r in results if r.get("hybrid_score", 0.0) > 0.6]\n'
    '        else:\n'
    '            relevant = [r for r in results if r["distance"] < 0.4]\n'
    '        if len(relevant) < self.min_chunks:\n'
    '            return self._no_answer(\n'
    '                query,\n'
    '                f"Слишком мало релевантных фрагментов ({len(relevant)} < {self.min_chunks}, "\n'
    '                f"distances: {[round(r[\'distance\'], 2) for r in results[:3]]}).",\n'
    '                partial_results=results,\n'
    '                search_query=search_query,\n'
    '                used_history=used_history,\n'
    '            )\n'
)


def main():
    print("=" * 70)
    print("apply_v3.30_C2b.py - hybrid: BM25-кандидаты + relevant по hybrid_score")
    print("=" * 70)

    print("\n[Guard до]")
    guard(RAG.exists(), f"{RAG} exists")

    text, has_bom, had_crlf = read_source(RAG)
    original = text
    print(f"  read: {len(text)} chars, BOM={has_bom}, CRLF={had_crlf}")

    print("\n[Guard содержимого]")
    guard("def _hybrid_search(self, query, collections, top_k):" in text, "_hybrid_search присутствует")
    guard(OLD_HYBRID in text, "старый _hybrid_search найден (точно)")
    guard(OLD_RELEVANT in text, "старый relevant найден (точно)")
    guard("v3.30-C2b" not in text, "C2b ещё не применён (нет дубля)")

    print("\n[Патч 1: _hybrid_search]")
    text = text.replace(OLD_HYBRID, NEW_HYBRID, 1)
    guard("v3.30-C2b" in text, "_hybrid_search: C2b вставлен")
    guard("bm25_only" in text, "BM25-кандидаты добавлены")
    guard("alpha = 0.3" in text, "адаптивный alpha (ascii-токены)")

    print("\n[Патч 2: answer() relevant]")
    text = text.replace(OLD_RELEVANT, NEW_RELEVANT, 1)
    guard('r.get("hybrid_score", 0.0) > 0.6' in text, "relevant по hybrid_score")
    guard('if self.use_hybrid and _HAS_BM25:' in text, "условие hybrid вставлено")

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
    print("DONE: C2b applied.")
    print("=" * 70)
    print("""
Дальше:
  python scripts\\chat.py
  > /history-clear
  > /ask Что такое MACD?
  > /history-clear
  > /ask Что такое RSI?
  > /history-clear
  > /ask Что такое Bollinger?
  > /history-clear
  > /ask Что такое ATR?
  > /history-clear
  > /ask что такое ставка
  > /quit

Ожидаемо:
  - MACD/RSI/Bollinger/ATR -> книга ТА или book_ta_v1, dist < 0.4, confidence > 0.5
  - ставка -> ar_*, как было (alpha=0.7)

Откат:
  copy scripts\\rag.py.bak_v3.30_C2b scripts\\rag.py
""")


if __name__ == "__main__":
    main()