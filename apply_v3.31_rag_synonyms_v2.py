from pathlib import Path

P = Path("scripts/rag.py")
src = P.read_text(encoding="utf-8")
block = Path("rag_synonyms_block.py").read_text(encoding="utf-8-sig")

if "QUERY_SYNONYMS" in src:
    print("QUERY_SYNONYMS already present, skip insert")
else:
    MARKER = "class RAG"
    if MARKER not in src:
        print("NOT FOUND: class RAG")
        raise SystemExit(1)
    src = src.replace(MARKER, block + MARKER, 1)
    print("QUERY_SYNONYMS + _expand_query inserted")

MARKER_DEF = "def answer(self, question"
idx = src.find(MARKER_DEF)
if idx < 0:
    print("NOT FOUND: def answer(self, question")
    raise SystemExit(1)

q1 = src.find('"""', idx)
if q1 < 0:
    print("NOT FOUND first docstring in answer()")
    raise SystemExit(1)
q2 = src.find('"""', q1 + 3)
if q2 < 0:
    print("NOT FOUND second docstring in answer()")
    raise SystemExit(1)

insert_pos = q2 + 3
tail = src[insert_pos:insert_pos + 500]
if "_expand_query" in tail:
    print("answer() already uses _expand_query")
else:
    snip = (
        "\n        # v3.31.3-hotfix: expand abbreviations before search\n"
        "        question = _expand_query(question)\n"
    )
    src = src[:insert_pos] + snip + src[insert_pos:]
    print("answer() patched")

P.write_text(src, encoding="utf-8")
print("PATCH APPLIED")
