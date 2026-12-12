from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\embedder.py")
text = TARGET.read_text(encoding="utf-8-sig")  # utf-8-sig УБИРАЕТ BOM
TARGET.write_text(text, encoding="utf-8")      # пишет БЕЗ BOM

import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")
    lines = text.splitlines()
    if 0 < e.lineno <= len(lines):
        print(f"  {lines[e.lineno-1]!r}")