"""Патч evolution_engine.py: _extract_code всегда вызывает Qwen, минуя шаблоны."""
from pathlib import Path
src = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = src.read_text(encoding="utf-8").splitlines()

start = None
indent = ""
for i, ln in enumerate(lines):
    if "def _extract_code(self, h: Hypothesis) -> str:" in ln:
        start = i + 1
        indent = ln[:len(ln) - len(ln.lstrip())]
        break

if start is None:
    print("ERROR: _extract_code not found")
    raise SystemExit(2)

end = None
for j in range(start, len(lines)):
    if lines[j].strip().startswith("def ") and j > start:
        end = j
        break

if end is None:
    print("ERROR: next method not found")
    raise SystemExit(2)

new_block = [
    indent + 'def _extract_code(self, h: Hypothesis) -> str:',
    indent + '    """В режиме эволюции всегда вызываем Qwen, минуя шаблоны."""',
    indent + '    text = h.text',
    indent + '    if "def " in text or "class " in text:',
    indent + '        return text',
    indent + '    # FIX: всегда вызываем Qwen, не используем шаблоны CodeGenerator',
    indent + '    return self._llm(',
    indent + '        f"Преврати гипотезу в Python-код с функциями/классами:\\n{text}\\n"',
    indent + '        f"Ответ — только код.", temperature=0.3,',
    indent + '    ) or text',
    indent + '',
]

lines[start:end] = new_block
src.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("FIX applied: _extract_code always calls Qwen")
print("written:", src, src.stat().st_size, "bytes")
