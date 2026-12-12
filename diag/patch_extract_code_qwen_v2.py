"""Патч evolution_engine.py: _extract_code всегда вызывает Qwen (построчный)."""
from pathlib import Path
src = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = src.read_text(encoding="utf-8").splitlines()

# Найти строку с cg.generate
target_line = None
for i, ln in enumerate(lines):
    if "self.cg.generate(description=text, use_llm=True)" in ln:
        target_line = i
        break

if target_line is None:
    print("TARGET LINE NOT FOUND - файл уже патчен или изменён")
    raise SystemExit(2)

print(f"found line {target_line + 1}: {lines[target_line].strip()}")

# Заменить блок try/except на прямой вызов Qwen
indent = "        "  # 8 пробелов
new_block = [
    indent + "# FIX: всегда вызываем Qwen, минуя шаблоны CodeGenerator",
    indent + "return self._llm(",
    indent + '    f"Преврати гипотезу в Python-код с функциями/классами:\\n{text}\\n"',
    indent + '    f"Ответ — только код.", temperature=0.3,',
    indent + ") or text",
]

# Найти начало try и конец except
try_line = None
except_line = None
for i in range(target_line, -1, -1):
    if "try:" in lines[i] and "cg.generate" in "".join(lines[i:target_line+1]):
        try_line = i
        break

for i in range(target_line, len(lines)):
    if lines[i].strip().startswith("return str(result)"):
        except_line = i + 1
        break

if try_line is None or except_line is None:
    print("ERROR: не найден try/except блок")
    raise SystemExit(2)

print(f"replacing lines {try_line + 1}..{except_line}")
lines[try_line:except_line] = new_block

src.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"written: {src} ({src.stat().st_size} bytes)")
