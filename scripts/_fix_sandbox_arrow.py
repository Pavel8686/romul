from pathlib import Path
TARGET = Path(r"G:\Romul\scripts\sandbox.py")
text = TARGET.read_text(encoding="utf-8")
text = text.replace("→", "->").replace("←", "<-").replace("—", "-").replace("–", "-")
text = text.lstrip("\ufeff")
TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"STILL BROKEN: line {e.lineno}: {e.msg}")
    lines = text.splitlines()
    if 0 < e.lineno <= len(lines):
        print(f"  {lines[e.lineno-1]!r}")