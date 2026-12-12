from pathlib import Path
P = Path("scripts/rag.py")
src = P.read_text(encoding="utf-8")

if "def _expand_abbr" in src:
    print("Already defined")
    raise SystemExit(0)

# Найти "class RAG" — вставим перед ним модульную функцию
MARKER = "class RAG"
if MARKER not in src:
    print("NOT FOUND: class RAG")
    raise SystemExit(1)

FN_BLOCK = '''def _expand_abbr(text: str) -> str:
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


'''

src = src.replace(MARKER, FN_BLOCK + MARKER, 1)
P.write_text(src, encoding="utf-8")
print("_expand_abbr added")
