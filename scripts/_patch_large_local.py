from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\embedder.py")
text = TARGET.read_text(encoding="utf-8-sig")

OLD = '"large": "intfloat/multilingual-e5-base",'
NEW = '"large": "G:/Romul/models/e5-base",'

if OLD in text:
    text = text.replace(OLD, NEW, 1)
    TARGET.write_text(text, encoding="utf-8")
    print("OK: large -> локальный путь")
else:
    print("[FAIL] не нашёл large в MODELS")
    # Показать строки 24-29
    lines = text.splitlines()
    for i, l in enumerate(lines[23:30], start=23):
        print(f"{i+1:4d}: {l!r}")

import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")