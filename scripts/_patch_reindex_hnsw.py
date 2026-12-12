from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\reindex_e5base.py")
text = TARGET.read_text(encoding="utf-8-sig")

if "hnsw:M" in text:
    print("SKIP: уже патчен")
    raise SystemExit(0)

OLD = 'collections[col_name] = dst.create_collection(\n                    col_name, metadata={"hnsw:space": "cosine"}\n                )'
NEW = '''collections[col_name] = dst.create_collection(
                    col_name,
                    metadata={
                        "hnsw:space": "cosine",
                        "hnsw:M": 4,
                        "hnsw:construction_ef": 10,
                        "hnsw:search_ef": 20,
                    }
                )'''

if OLD not in text:
    print("[FAIL] не нашёл create_collection")
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if "create_collection" in l:
            print(f"{i+1:4d}: {l}")
    raise SystemExit(1)

text = text.replace(OLD, NEW, 1)
print("OK: hnsw:M=4, construction_ef=10")

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")