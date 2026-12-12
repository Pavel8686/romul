"""
scripts/apply_v3.30_C2.py
v3.30 C2: фикс _hybrid_search в scripts/rag.py.

Три бага:
1. BM25-кандидаты не добавляются — только фильтруются cosine-топ. MACD
   (BM25 score=10.46) не в cosine-топ-15 -> hybrid его не видит.
2. distance остаётся cosine (0.54) -> relevant (dist < 0.4) отбрасывает.
3. alpha=0.7 глобальный -> для аббревиатур BM25 глушится.

Фиксы:
1. Добавить топ-N BM25-кандидатов (через get_collection().get(ids=[...])).
2. distance = 1 - hybrid_score.
3. Адаптивный alpha: для ascii-запросов len<=10 без пробелов -> alpha=0.3.

Запуск:  python scripts\apply_v3.30_C2.py
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAG = ROOT / "scripts" / "rag.py"
BAK = ROOT / "scripts" / "rag.py.bak_v3.30_C2"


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
# Старый _hybrid_search (по факту, строки 250-293)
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
    '        """Гибрид BM25 + cosine (v3.30-C2).\n'
    '\n'
    '        Фиксы C2:\n'
    '        1. Добавляем топ-N BM25-кандидатов (не только фильтруем cosine-топ).\n'
    '        2. distance = 1 - hybrid_score (для relevant = dist < 0.4).\n'
    '        3. Адаптивный alpha: для ascii-аббревиатур alpha=0.3 (BM25 доминирует).\n'
    '        """\n'
    '        candidates = []\n'
    '        seen_ids = set()\n'
    '\n'
    '        # 1) Cosine-кандидаты\n'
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
    '            # топ-N BM25-кандидатов\n'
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
    '            # метаданные + текст через ChromaDB\n'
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
    '        # 4) Адаптивный alpha\n'
    '        alpha = self.hybrid_alpha\n'
    '        q_stripped = (query or "").strip()\n'
    '        if q_stripped and q_stripped.isascii() and len(q_stripped) <= 10 and " " not in q_stripped:\n'
    '            alpha = 0.3\n'
    '\n'
    '        # 5) hybrid_score + distance = 1 - hybrid\n'
    '        for r in candidates:\n'
    '            cosine_sim = max(0.0, 1.0 - r["distance"]) if not r.get("bm25_only") else 0.0\n'
    '            bm25_norm = (r["bm25_score"] - mn) / span\n'
    '            hybrid = alpha * cosine_sim + (1 - alpha) * bm25_norm\n'
    '            r["hybrid_score"] = hybrid\n'
    '            r["distance"] = max(0.0, 1.0 - hybrid)\n'
    '\n'
    '        candidates.sort(key=lambda x: x["distance"])\n'
    '        return candidates[:top_k]\n'
)


def main():
    print("=" * 70)
    print("apply_v3.30_C2.py - фикс _hybrid_search")
    print("=" * 70)

    print("\n[Guard до]")
    guard(RAG.exists(), f"{RAG} exists")

    text, has_bom, had_crlf = read_source(RAG)
    original = text
    print(f"  read: {len(text)} chars, BOM={has_bom}, CRLF={had_crlf}")

    print("\n[Guard содержимого]")
    guard("def _hybrid_search(self, query, collections, top_k):" in text, "_hybrid_search присутствует")
    guard(OLD_HYBRID in text, "старый _hybrid_search найден (точно)")
    guard("v3.30-C2" not in text, "C2 ещё не применён (нет дубля)")

    print("\n[Патч]")
    text = text.replace(OLD_HYBRID, NEW_HYBRID, 1)
    guard("v3.30-C2" in text, "новый _hybrid_search вставлен")
    guard("bm25_only" in text, "BM25-кандидаты добавлены")
    guard('alpha = 0.3' in text, "адаптивный alpha вставлен")
    guard('r["distance"] = max(0.0, 1.0 - hybrid)' in text, "distance = 1 - hybrid")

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
    print("DONE: C2 applied (hybrid fix).")
    print("=" * 70)
    print("""
Дальше:
  python scripts\\chat.py
  > /history-clear
  > /ask Что такое MACD?
  > /ask Что такое RSI?
  > /ask Что такое Bollinger?
  > /ask Что такое ATR?
  > /history-clear
  > /ask что такое ставка
  > /quit

Ожидаемо:
  - MACD/RSI/Bollinger/ATR -> книга ТА, dist < 0.4, confidence > 0.5
  - ставка -> ar_2011 (как было, alpha=0.7)

Откат:
  copy scripts\\rag.py.bak_v3.30_C2 scripts\\rag.py
""")


if __name__ == "__main__":
    main()