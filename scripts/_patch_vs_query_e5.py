from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\vector_store.py")
text = TARGET.read_text(encoding="utf-8-sig")  # убирает BOM, если есть

if "embed_query_e5" in text:
    print("SKIP: уже патчен")
    raise SystemExit(0)

OLD = '        q_emb = self.embed(query)\n'
NEW = '''        # e5: search должен использовать query-префикс (одиночный embed)
        if getattr(self.embedder, "_is_e5", False):
            q_emb = [self.embedder.embed(query)]  # embed() → query:
        else:
            q_emb = self.embed(query)
'''
if OLD not in text:
    print("[FAIL] не нашёл q_emb = self.embed(query)")
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if "q_emb" in l:
            print(f"{i+1:4d}: {l}")
    raise SystemExit(1)

text = text.replace(OLD, NEW, 1)
print("OK: search → query-префикс")

TARGET.write_text(text, encoding="utf-8")  # пишет БЕЗ BOM
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")
    lines = text.splitlines()
    if 0 < e.lineno <= len(lines):
        print(f"  {lines[e.lineno-1]!r}")