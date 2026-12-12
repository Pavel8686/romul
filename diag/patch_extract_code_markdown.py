"""Fix _extract_code: strip markdown code blocks."""
from pathlib import Path
import re

src = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = src.read_text(encoding="utf-8").splitlines()

# Найти метод _extract_code
start = None
for i, ln in enumerate(lines):
    if "def _extract_code(self, h: Hypothesis) -> str:" in ln:
        start = i
        break

if start is None:
    print("ERROR: _extract_code not found")
    raise SystemExit(2)

# Найти конец метода (следующий def на том же уровне отступа)
indent = len(lines[start]) - len(lines[start].lstrip())
end = None
for j in range(start + 1, len(lines)):
    ln = lines[j]
    if ln.strip() and not ln.startswith(" " * (indent + 1)):
        if ln.strip().startswith(("def ", "class ", "@")):
            end = j
            break

if end is None:
    end = len(lines)

print(f"replacing lines {start + 1}..{end}")

# Новый метод _extract_code с очисткой от markdown
new_method = [
    "    def _extract_code(self, h: Hypothesis) -> str:",
    '        """В режиме эволюции всегда вызываем Qwen, минуя шаблоны CodeGenerator."""',
    "        text = h.text",
    '        if "def " in text or "class " in text:',
    "            return text",
    "        # FIX: всегда вызываем Qwen, не используем шаблоны CodeGenerator",
    "        code = self._llm(",
    '            f"Преврати гипотезу в Python-код с функциями/классами:\\n{text}\\n"',
    '            f"Ответ — только код.", temperature=0.3,',
    "        ) or text",
    "        # FIX: strip markdown code blocks",
    '        code = code.replace("```python", "").replace("```", "").strip()',
    "        return code",
    "",
]

lines[start:end] = new_method
src.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"written: {src} ({src.stat().st_size} bytes)")
