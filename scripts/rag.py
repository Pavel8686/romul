"""
rag.py
B5 + B8.Б + V3.20 — RAG. Контейнер language. Версия Romul v3.20.

Romul отвечает на вопросы с опорой на знания.
Режимы: extract (цитаты) или generate (LLM).
V3.20: поддержка истории диалога — расширение поискового запроса.
"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore

# V3.24.2: гибридный поиск BM25 + cosine
try:
    from rank_bm25 import BM25Okapi
    _HAS_BM25 = True
except ImportError:
    BM25Okapi = None
    _HAS_BM25 = False
    print("  rank_bm25 не установлен — гибридный поиск отключён")



# =========================================================
# v3.30-B: лемматизация для BM25 (pymorphy3)
# =========================================================
_LEMMA_CACHE = {}
_MORPH = None


def _lemmatize(word):
    """Лемма слова через pymorphy3 с кэшем.

    Fallback: word как есть (если pymorphy3 не установлен или ошибка).
    """
    global _MORPH
    if not word:
        return word
    cached = _LEMMA_CACHE.get(word)
    if cached is not None:
        return cached
    try:
        if _MORPH is None:
            from pymorphy3 import MorphAnalyzer
            _MORPH = MorphAnalyzer()
        lemma = _MORPH.parse(word)[0].normal_form
    except Exception:
        lemma = word
    _LEMMA_CACHE[word] = lemma
    return lemma

QUERY_SYNONYMS = {
    # V4.3.1: рус -> англ (coding)
    "бинарный поиск": "binary search",
    "стек": "stack",
    "очередь": "queue",
    "сортировка": "sort",
    "быстрая сортировка": "quicksort quick sort",
    "пузырьком": "bubble sort",
    "слиянием": "merge sort",
    "паттерн": "pattern",
    "singleton": "singleton одиночка",
    "одиночка": "singleton",
    "дерево": "tree",
    "граф": "graph",
    "хэш": "hash",
    "таблица": "table",
    "рекурсия": "recursion",
    "мемоизация": "memoization",
    "динамическое программирование": "dynamic programming dp",

    "capm": "Capital Asset Pricing Model",
    "apt": "Arbitrage Pricing Theory",
    "rsi": "Relative Strength Index индекс относительной силы",
    "macd": "Moving Average Convergence Divergence",
    "atr": "Average True Range",
    "bollinger": "Bollinger Bands полосы Боллинджера",
    "ema": "Exponential Moving Average",
    "sma": "Simple Moving Average",
    "adx": "Average Directional Index",
    "cci": "Commodity Channel Index",
    "obv": "On Balance Volume",
    "sharpe": "Sharpe ratio коэффициент Шарпа",
    "treynor": "Treynor ratio",
    "jensen": "Jensen alpha",
    "var": "Value at Risk",
    "es": "Expected Shortfall",
}


def _expand_abbr(text: str) -> str:
    """v3.31.3-hotfix: expand abbreviations to full names."""
    if not text:
        return text
    low = text.lower()
    add = []
    for abbr, full in QUERY_SYNONYMS.items():
        if abbr in low and full.lower() not in low:
            add.append(full)
    if add:
        return text + " " + " ".join(add)
    return text


class RAG:
    """Retrieval-Augmented Generation для Romul."""

    def __init__(self, root=None, top_k=5, confidence_threshold=0.3,
                 use_llm=False, history_window=4):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.vstore = VectorStore(self.root)
        self.top_k = top_k
        self.confidence_threshold = confidence_threshold
        self.use_llm = use_llm
        # V3.20: сколько последних реплик учитывать при расширении запроса
        self.history_window = history_window
        # V3.24.2: гибридный поиск
        self.use_hybrid = True
        self.hybrid_alpha = 0.7
        self._bm25_cache = {}
        self._bm25_cache_ts = {}
        self._bm25_cache_ttl = 300
        # V3.25.1: confidence 2.0
        self.min_chunks = 2  # V4.3.1: 3 -> 2 (coding: 2 chunks = ответ)
        self.source_prefix_weights = {
            "book_": 1.0,
            "ar_":   0.9,
            "test":  0.5,
        }
        self.default_source_weight = 0.85
        self.freshness_decay_days = 365

    def answer(self, query, collections=None, top_k=None, history=None):
        """Ответ на вопрос. V3.20: history — список {"role", "text"}."""
        if top_k is None:
            top_k = self.top_k

        if collections is None:
            collections = ["knowledge_general", "knowledge_finance", "knowledge_coding"]

        # V3.20: расширяем поисковый запрос историей диалога
        search_query = self._expand_query(query, history)
        used_history = len(history or [])

        results = self._search(search_query, collections, top_k)

        if not results:
            return self._no_answer(
                query, "Нет релевантных знаний в базе.",
                search_query=search_query, used_history=used_history,
            )
        # V3.25.1: явный отказ, если < min_chunks
        # V3.25.1b: явный отказ, если мало РЕЛЕВАНТНЫХ фрагментов (distance < 0.4)
        # V4.3.1: порог 0.4 -> 0.5 (русские книги: GOF, paraphrase weak)
        relevant = [r for r in results if r["distance"] < 0.5]
        if len(relevant) < self.min_chunks:
            return self._no_answer(
                query,
                f"Слишком мало релевантных фрагментов ({len(relevant)} < {self.min_chunks}, "
                f"distances: {[round(r['distance'], 2) for r in results[:3]]}).",
                partial_results=results,
                search_query=search_query,
                used_history=used_history,
            )

        avg_distance = sum(r["distance"] for r in results[:3]) / min(3, len(results))
        base_confidence = round(max(0.0, 1.0 - avg_distance), 3)
        confidence = self._scale_confidence(base_confidence, results)

        if confidence < self.confidence_threshold:
            return self._no_answer(
                query,
                f"Низкая уверенность ({confidence}, base={base_confidence}). Фрагменты могут быть нерелевантны.",
                partial_results=results,
                search_query=search_query,
                used_history=used_history,
            )

        answer_text = self._compose_answer(query, results)

        citations = []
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

        return {
            "query": query,
            "search_query": search_query,      # V3.20
            "used_history": used_history,      # V3.20
            "answer": answer_text,
            "citations": citations,
            "base_confidence": base_confidence,
            "confidence": confidence,
            "collection": results[0].get("collection", "unknown"),
            "timestamp": datetime.now().isoformat(),
            "mode": "generate" if self.use_llm else "extract",
        }

    def _expand_query(self, query, history):
        """V3.20: расширить запрос последними user-репликами из истории."""
        # v3.31.3-hotfix: expand abbreviations
        query = _expand_abbr(query)

        if not history:
            return query
        user_msgs = [h.get("text", "") for h in history if h.get("role") == "user"]
        user_msgs = [m for m in user_msgs if m]
        if not user_msgs:
            return query
        # V4.3.1: история только для коротких запросов (<3 слов), чтобы не перебивать тему
        if len(query.split()) >= 3:
            return query
        # Последние 2 user-вопроса + текущий
        recent = user_msgs[-2:]
        return " ".join(recent + [query])

    def _search(self, query, collections, top_k):
        # V3.24.2: гибридный поиск
        if self.use_hybrid and _HAS_BM25:
            return self._hybrid_search(query, collections, top_k)

        all_results = []
        for c in collections:
            try:
                for r in self.vstore.search(query, n_results=top_k, collection=c):
                    r["collection"] = c
                    all_results.append(r)
            except Exception as e:
                print(f"  Ошибка в коллекции {c}: {e}")
        all_results.sort(key=lambda x: x["distance"])
        return all_results[:top_k]
    # =========================================================
    # V3.24.2: Гибридный поиск (BM25 + cosine)
    # =========================================================

    def _tokenize(self, text):
        """v3.30-B: токенизация с лемматизацией (pymorphy3).

        ставка / ставки / ставку / ставке → 'ставка'.
        Кэш лемм на уровне модуля — иначе BM25 на 65k+ док станет
        очень медленным при первом построении.
        """
        import re
        words = re.findall(r'\w+', text.lower())
        return [_lemmatize(w) for w in words]

    def _get_bm25(self, collection):
        """Возвращает (BM25Okapi, ids, docs) для коллекции. Кэш с TTL + проверкой count."""
        import time
        if not _HAS_BM25:
            return None, [], []

        now = time.time()
        cached = self._bm25_cache.get(collection)
        cached_ts = self._bm25_cache_ts.get(collection, 0)

        if cached is not None and (now - cached_ts) < self._bm25_cache_ttl:
            try:
                current_count = self.vstore.count(collection)
                if current_count == cached["count"]:
                    return cached["bm25"], cached["ids"], cached["docs"]
                else:
                    print(f"  BM25: {collection} изменилась ({cached['count']}->{current_count}), перестроение")
            except Exception:
                pass

        t0 = time.time()
        try:
            data = self.vstore.get_all(collection)
        except Exception as e:
            print(f"  BM25: ошибка чтения {collection}: {e}")
            return None, [], []

        ids = data.get("ids", [])
        docs = data.get("documents", [])
        if not ids or not docs:
            return None, [], []

        tokenized = [self._tokenize(d) for d in docs]
        bm25 = BM25Okapi(tokenized)

        self._bm25_cache[collection] = {"bm25": bm25, "ids": ids, "docs": docs, "count": len(ids)}
        self._bm25_cache_ts[collection] = now
        print(f"  BM25: {collection} — {len(ids)} док, {time.time()-t0:.1f} сек")
        return bm25, ids, docs

    def _bm25_rebuild(self, collection=None):
        """Сбрасывает кэш BM25."""
        if collection:
            self._bm25_cache.pop(collection, None)
            self._bm25_cache_ts.pop(collection, None)
            return f"BM25 кэш сброшен: {collection}"
        self._bm25_cache.clear()
        self._bm25_cache_ts.clear()
        return "BM25 кэш сброшен полностью"

    def _hybrid_search(self, query, collections, top_k):
        """Гибрид BM25 + cosine (v3.30-C2c).

        - BM25-кандидаты (top_k * 10).
        - alpha=0.0 для ascii-токенов (MACD/RSI/ATR) -> только BM25.
        - Для bm25_only: distance = 1 - bm25_norm (relevant = dist < 0.4).
        - Для cosine: distance НЕ меняется (ставка работает).
        """
        candidates = []
        seen_ids = set()

        # 1) cosine-кандидаты
        for c in collections:
            try:
                for r in self.vstore.search(query, n_results=top_k * 3, collection=c):
                    rid = (c, r.get("id"))
                    if rid in seen_ids:
                        continue
                    seen_ids.add(rid)
                    r["collection"] = c
                    candidates.append(r)
            except Exception as e:
                print(f"  Ошибка cosine в {c}: {e}")

        # 2) BM25-кандидаты (top_k * 10, которых нет в cosine)
        # v3.30-C2c-fix4: bm25_only только для известных ascii-терминов
        _KNOWN_TERMS = {
            "macd", "rsi", "atr", "bollinger", "ema", "sma", "adx", "cci",
            "obv", "va", "adl", "roc", "mfi", "stochastic", "fibonacci",
            "kdj", "vwap", "pivot", "ichimoku", "sar", "parabolic",
            "python", "numpy", "pandas", "def", "class", "import",
            # V4.3.1: русские coding-термины (paraphrase weak -> bm25_only)
            "одиночка", "singleton", "стек", "stack", "очередь", "queue",
            "бинарный", "binary", "сортировка", "sort", "пузырьком",
            "дерево", "tree", "граф", "graph", "хэш", "hash",
            "рекурсия", "recursion", "мемоизация", "memoization",
        }
        query_tokens = self._tokenize(query)
        _has_known_term = any(t in _KNOWN_TERMS for t in query_tokens)
        bm25_by_collection = {}
        for c in collections:
            bm25, ids, docs = self._get_bm25(c)
            if bm25 is None:
                continue
            scores = bm25.get_scores(query_tokens)
            bm25_by_collection[c] = dict(zip(ids, scores))

            if not _has_known_term:
                continue

            top_idx = sorted(range(len(scores)), key=lambda i: -scores[i])[:top_k * 10]
            new_ids = []
            for idx in top_idx:
                if scores[idx] <= 0.5:
                    continue
                bid = ids[idx]
                rid = (c, bid)
                if rid in seen_ids:
                    continue
                seen_ids.add(rid)
                new_ids.append(bid)

            if new_ids:
                try:
                    col = self.vstore.get_collection(c)
                    got = col.get(ids=new_ids, include=["documents", "metadatas"])
                    got_ids = got.get("ids", [])
                    got_docs = got.get("documents", [])
                    got_metas = got.get("metadatas", [])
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
                except Exception as e:
                    print(f"  Ошибка get BM25-кандидатов в {c}: {e}")

        if not candidates:
            return []

        # 3) BM25 raw scores
        bm25_raw = []
        for r in candidates:
            c = r["collection"]
            bm25_score = 0.0
            if c in bm25_by_collection:
                bm25_score = bm25_by_collection[c].get(r.get("id"), 0.0)
            r["bm25_score"] = float(bm25_score)
            bm25_raw.append(r["bm25_score"])

        if bm25_raw:
            mn, mx = min(bm25_raw), max(bm25_raw)
            span = (mx - mn) if (mx - mn) > 1e-9 else 1.0
        else:
            mn, span = 0.0, 1.0

        # 4) alpha: ascii-токены -> 0.0 (только BM25)
        alpha = self.hybrid_alpha
        ascii_tokens = [t for t in query_tokens if t.isascii() and len(t) <= 10]
        if ascii_tokens:
            alpha = 0.0

        # 5) hybrid_score + distance (cosine НЕ трогаем, bm25_only -> 1-hybrid)
        for r in candidates:
            bm25_norm = (r["bm25_score"] - mn) / span
            if r.get("bm25_only"):
                r["hybrid_score"] = (1 - alpha) * bm25_norm
                # v3.30-C2c-fix2: мусорные BM25 (hybrid < 0.5) -> distance=1.0
                if r["hybrid_score"] >= 0.5:
                    r["distance"] = max(0.0, 1.0 - r["hybrid_score"])
                else:
                    r["distance"] = 1.0
            else:
                cosine_sim = max(0.0, 1.0 - r["distance"])
                r["hybrid_score"] = alpha * cosine_sim + (1 - alpha) * bm25_norm

        candidates.sort(key=lambda x: x["hybrid_score"], reverse=True)
        return candidates[:top_k]

    # =========================================================
    # V3.25.1: Confidence 2.0
    # =========================================================

    def _source_weight(self, results):
        weights = []
        for r in results[:3]:
            src = (r.get("metadata") or {}).get("source", "unknown")
            w = self.default_source_weight
            for prefix, pw in self.source_prefix_weights.items():
                if src.startswith(prefix):
                    w = pw
                    break
            weights.append(w)
        return sum(weights) / len(weights) if weights else 0.0

    def _freshness_weight(self, results):
        from datetime import datetime
        now = datetime.now()
        weights = []
        for r in results[:3]:
            meta = r.get("metadata") or {}
            src = meta.get("source", "")
            if not src.startswith("ar_"):
                weights.append(1.0)
                continue
            pub = meta.get("published")
            if not pub:
                weights.append(0.9)
                continue
            try:
                pub_dt = datetime.fromisoformat(pub[:10])
                days = (now - pub_dt).days
                weights.append(1.0 if days <= self.freshness_decay_days else 0.8)
            except Exception:
                weights.append(0.9)
        return sum(weights) / len(weights) if weights else 0.0

    def _support_weight(self, results):
        return min(1.0, len(results) / self.min_chunks)

    def _scale_confidence(self, base_confidence, results):
        sw = self._source_weight(results)
        fw = self._freshness_weight(results)
        sup = self._support_weight(results)
        return round(max(0.0, min(1.0, base_confidence * sw * fw * sup)), 3)


    def _compose_answer(self, query, results):
        def _doc(r):
            """v3.30-C2c-fix: document или text (для bm25_only)."""
            return r.get("document") or r.get("text") or ""

        if not self.use_llm:
            best = _doc(results[0]).strip()
            if len(best) > 400:
                best = best[:400] + "..."
            return best

        try:
            from llm_generate import generate as llm_generate
        except Exception as e:
            print(f"  LLM недоступна: {e}. Fallback на extract.")
            return _doc(results[0])[:400]

        context_parts = []
        for i, r in enumerate(results[:5], 1):
            context_parts.append(f"[{i}] {_doc(r)[:300]}")
        context = "\n\n".join(context_parts)

        prompt = (
            f"Ты — финансовый аналитик. Ответь на вопрос КРАТКО (2-4 предложения), "
            f"используя ТОЛЬКО информацию из фрагментов ниже. "
            f"Если во фрагментах нет ответа — напиши «Не знаю».\n\n"
            f"Фрагменты:\n{context}\n\n"
            f"Вопрос: {query}\n\n"
            f"Краткий ответ (только из фрагментов):\n"
        )

        try:
            generated = llm_generate(
                prompt,
                max_length=150,
                temperature=0.7,
                top_k=50,
                top_p=0.9,
                repetition_penalty=1.1,
            )
            if generated.startswith(prompt):
                generated = generated[len(prompt):].strip()
            return generated
        except Exception as e:
            print(f"  LLM-ошибка: {e}. Fallback на extract.")
            return _doc(results[0])[:400]

    def _no_answer(self, query, reason, partial_results=None,
                   search_query=None, used_history=0):
        return {
            "query": query,
            "search_query": search_query or query,   # V3.20
            "used_history": used_history,            # V3.20
            "answer": f"Я не знаю. {reason}",
            "citations": [],
            "confidence": 0.0,
            "collection": None,
            "timestamp": datetime.now().isoformat(),
            "reason": reason,
            "partial_results": partial_results or [],
        }

    def format_answer(self, result):
        print()
        print("=" * 60)
        print(f"Вопрос: {result['query']}")
        # V3.20: отладочная строка
        if result.get("used_history"):
            print(f"  [история: {result['used_history']} реплик, "
                  f"запрос расширен]")
        print("=" * 60)
        print(f"Ответ: {result['answer']}")
        print()
        if result.get("base_confidence") is not None:
            print(f"  (base: {result['base_confidence']})")
        print(f"Уверенность: {result['confidence']}")
        if result.get("mode"):
            print(f"Режим: {result['mode']}")
        if result["citations"]:
            print(f"Источники ({len(result['citations'])}):")
            for i, c in enumerate(result["citations"], 1):
                print(f"  {i}. [{c['source']}] dist={c['distance']} — {c['text'][:80]}...")
        print("=" * 60)
        print()


if __name__ == "__main__":
    print("=" * 60)
    print("Тест RAG")
    print("=" * 60)
    print()

    for use_llm in [False, True]:
        print(f"\n{'='*60}")
        print(f"Режим: {'generate (LLM)' if use_llm else 'extract'}")
        print(f"{'='*60}")
        rag = RAG(use_llm=use_llm)

        for q in ["Что такое RSI?", "Что влияет на курс рубля?"]:
            result = rag.answer(q)
            rag.format_answer(result)
