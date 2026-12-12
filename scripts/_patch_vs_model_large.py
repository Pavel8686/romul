from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\vector_store.py")
text = TARGET.read_text(encoding="utf-8-sig")

OLD = 'def __init__(self, root=None, model_key="small"):'
NEW = 'def __init__(self, root=None, model_key="large"):'

if OLD in text:
    text = text.replace(OLD, NEW, 1)
    TARGET.write_text(text, encoding="utf-8")
    print("OK: model_key small -> large")
elif NEW in text:
    print("SKIP: уже large")
else:
    print("[FAIL] не нашёл сигнатуру")
    lines = text.splitlines()
    for i, l in enumerate(lines[28:32], start=28):
        print(f"{i+1:4d}: {l!r}")
    raise SystemExit(1)

import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")