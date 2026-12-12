# _merge_v3251.py — V3.25.1 merge script (Confidence 2.0)
import ast
from pathlib import Path

RAG = Path("scripts/rag.py")
src = RAG.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"lines: {len(lines)}")

# Guards
assert len(lines) == 332, f"expected 332, got {len(lines)}"
assert lines[47] == "        self._bm25_cache_ttl = 300", f"48: {lines[47]!r}"
assert lines[63] == "        if not results:", f"64: {lines[63]!r}"
assert "avg_distance = sum" in lines[69], f"70: {lines[69]!r}"
assert "confidence = round" in lines[70], f"71: {lines[70]!r}"
assert "Низкая уверенность" in lines[75], f"76: {lines[75]!r}"
assert lines[99] == '            "confidence": confidence,', f"100: {lines[99]!r}"
assert lines[237] == "    def _compose_answer(self, query, results):", f"238: {lines[237]!r}"
assert lines[306] == '        print(f"Уверенность: {result[\'confidence\']}")', f"307: {lines[306]!r}"
print("Guards passed")

# Insert 1: __init__ fields
insert1 = [
    "        # V3.25.1: confidence 2.0",
    "        self.min_chunks = 3",
    "        self.source_prefix_weights = {",
    '            "book_": 1.0,',
    '            "ar_":   0.9,',
    '            "test":  0.5,',
    "        }",
    "        self.default_source_weight = 0.85",
    "        self.freshness_decay_days = 365",
]

# Insert 2: min_chunks in answer
insert2 = [
    "        # V3.25.1: явный отказ, если < min_chunks",
    "        if len(results) < self.min_chunks:",
    "            return self._no_answer(",
    "                query,",
    '                f"Слишком мало релевантных фрагментов ({len(results)} < {self.min_chunks}).",',
    "                partial_results=results,",
    "                search_query=search_query,",
    "                used_history=used_history,",
    "            )",
]

# Replace 70-71 (2 -> 3 lines)
replace_70_71 = [
    '        avg_distance = sum(r["distance"] for r in results[:3]) / min(3, len(results))',
    "        base_confidence = round(max(0.0, 1.0 - avg_distance), 3)",
    "        confidence = self._scale_confidence(base_confidence, results)",
]

# Replace 76 (1 -> 1 line)
replace_76 = [
    '                f"Низкая уверенность ({confidence}, base={base_confidence}). Фрагменты могут быть нерелевантны.",',
]

# Insert 3: 4 helper methods
insert3 = [
    "    # =========================================================",
    "    # V3.25.1: Confidence 2.0",
    "    # =========================================================",
    "",
    "    def _source_weight(self, results):",
    "        weights = []",
    "        for r in results[:3]:",
    '            src = (r.get("metadata") or {}).get("source", "unknown")',
    "            w = self.default_source_weight",
    "            for prefix, pw in self.source_prefix_weights.items():",
    "                if src.startswith(prefix):",
    "                    w = pw",
    "                    break",
    "            weights.append(w)",
    "        return sum(weights) / len(weights) if weights else 0.0",
    "",
    "    def _freshness_weight(self, results):",
    "        from datetime import datetime",
    "        now = datetime.now()",
    "        weights = []",
    "        for r in results[:3]:",
    '            meta = r.get("metadata") or {}',
    '            src = meta.get("source", "")',
    '            if not src.startswith("ar_"):',
    "                weights.append(1.0)",
    "                continue",
    '            pub = meta.get("published")',
    "            if not pub:",
    "                weights.append(0.9)",
    "                continue",
    "            try:",
    "                pub_dt = datetime.fromisoformat(pub[:10])",
    "                days = (now - pub_dt).days",
    "                weights.append(1.0 if days <= self.freshness_decay_days else 0.8)",
    "            except Exception:",
    "                weights.append(0.9)",
    "        return sum(weights) / len(weights) if weights else 0.0",
    "",
    "    def _support_weight(self, results):",
    "        return min(1.0, len(results) / self.min_chunks)",
    "",
    "    def _scale_confidence(self, base_confidence, results):",
    "        sw = self._source_weight(results)",
    "        fw = self._freshness_weight(results)",
    "        sup = self._support_weight(results)",
    "        return round(max(0.0, min(1.0, base_confidence * sw * fw * sup)), 3)",
    "",
]

# Insert 4: base_confidence in result
insert4 = [
    '            "base_confidence": base_confidence,',
]

# Insert 5: format_answer
insert5 = [
    '        if result.get("base_confidence") is not None:',
    '            print(f"  (base: {result[\'base_confidence\']})")',
]

# Build new lines
new = []
new += lines[0:48]          # 1-48
new += insert1               # fields
new += lines[48:63]          # 49-63
new += lines[63:64]          # 64
new += lines[64:68]          # 65-68
new += insert2               # min_chunks
new += lines[68:69]          # 69
new += replace_70_71         # 70-71 (3 lines)
new += lines[71:75]          # 72-75
new += replace_76            # 76 (1 line)
new += lines[76:99]          # 77-99
new += insert4               # base_confidence
new += lines[99:236]         # 100-236
new += insert3               # 4 helpers
new += lines[236:306]        # 237-306
new += insert5               # base in format
new += lines[306:]           # 307-332

print(f"new lines: {len(new)}")
assert 390 <= len(new) <= 430, f"unexpected new length: {len(new)}"

# Backup
bak = Path("scripts/rag.py.bak_before_v3251")
bak.write_text(src, encoding="utf-8")
print(f"backup: {bak}")

# Write
new_src = "\n".join(new) + "\n"
RAG.write_text(new_src, encoding="utf-8")
print("written")

# Verify
ast.parse(new_src)
print("SYNTAX OK")
