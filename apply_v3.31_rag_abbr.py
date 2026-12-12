from pathlib import Path

P = Path("scripts/rag.py")
src = P.read_text(encoding="utf-8")

# 1) Переименовать модульную функцию: def _expand_query(text: str) -> str:
OLD_FN = "def _expand_query(text: str) -> str:"
NEW_FN = "def _expand_abbr(text: str) -> str:"
if OLD_FN in src:
    src = src.replace(OLD_FN, NEW_FN, 1)
    print("Renamed _expand_query -> _expand_abbr")
elif NEW_FN in src:
    print("Already renamed")
else:
    print("NOT FOUND module _expand_query")

# 2) В методе _expand_query (self, query, history) — вставить первой строкой
#    query = _expand_abbr(query)
METHOD_HEAD = "    def _expand_query(self, query, history):"
if METHOD_HEAD not in src:
    print("NOT FOUND method _expand_query")
    raise SystemExit(1)

idx = src.find(METHOD_HEAD)
# найти docstring после него (или первую строку)
q1 = src.find('"""', idx)
if q1 >= 0:
    q2 = src.find('"""', q1 + 3)
    insert_pos = q2 + 3
else:
    nl = src.find("\n", idx)
    insert_pos = nl + 1

tail = src[insert_pos:insert_pos + 300]
if "_expand_abbr(" in tail:
    print("Method already calls _expand_abbr")
else:
    snip = "\n        # v3.31.3-hotfix: expand abbreviations\n        query = _expand_abbr(query)\n"
    src = src[:insert_pos] + snip + src[insert_pos:]
    print("Method _expand_query patched")

P.write_text(src, encoding="utf-8")
print("PATCH APPLIED")
