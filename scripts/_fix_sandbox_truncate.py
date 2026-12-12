from pathlib import Path

TARGET = Path(r"G:\Romul\scripts\sandbox.py")
lines = TARGET.read_text(encoding="utf-8").splitlines(keepends=True)

# Ищем строку, которая начинается с "---" или "## V4.2.1"
cut_at = None
for i, line in enumerate(lines):
    s = line.strip()
    if s == "---" or s.startswith("## V4.2.1") or s.startswith("## Версия"):
        cut_at = i
        break

if cut_at is None:
    print("[FAIL] не нашёл маркер вставки журнала")
    raise SystemExit(1)

# Обрезаем до cut_at (не включая строку с маркером)
new_lines = lines[:cut_at]
# Убираем пустые строки в конце
while new_lines and not new_lines[-1].strip():
    new_lines.pop()
# Убедимся, что файл заканчивается переводом строки
new_text = "".join(new_lines) + "\n"

TARGET.write_text(new_text, encoding="utf-8")
print(f"OK: обрезано до {cut_at} строк")

import ast
try:
    ast.parse(new_text)
    print("SYNTAX OK")
except SyntaxError as e:
    print(f"STILL BROKEN: line {e.lineno}: {e.msg}")
    src_lines = new_text.splitlines()
    if 0 < e.lineno <= len(src_lines):
        print(f"  {src_lines[e.lineno-1]!r}")