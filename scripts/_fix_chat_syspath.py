from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\chat.py")
text = TARGET.read_text(encoding="utf-8")

OLD = '''sys.path.insert(0, str(Path(__file__).resolve().parent))

from core import Core'''
NEW = '''sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).parent.parent))  # G:\\Romul снова впереди — для from scripts.X

from core import Core'''

if OLD in text:
    text = text.replace(OLD, NEW, 1)
    print("OK: sys.path исправлен (parent.parent впереди)")
else:
    print("[FAIL] не нашёл OLD — проверьте файл вручную")
    # Показать строки 15-25
    lines = text.splitlines()
    for i, l in enumerate(lines[14:26], start=15):
        print(f"{i:4d}: {l!r}")

TARGET.write_text(text, encoding="utf-8")
import ast
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"SYNTAX ERROR: {e}")