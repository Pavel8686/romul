"""Патч evolution_engine.py: fitness_coding использует сильный оракул."""
from pathlib import Path
src = Path(r"G:\Romul\scripts\evolution_engine.py")
lines = src.read_text(encoding="utf-8").splitlines()

TARGET = "test_code = self.tg.generate(code, description=h.text)"
idx = None
for i, ln in enumerate(lines):
    if TARGET in ln:
        idx = i
        break
if idx is None:
    print("TARGET LINE NOT FOUND - файл изменён?")
    raise SystemExit(2)

indent = lines[idx][:len(lines[idx]) - len(lines[idx].lstrip())]
print("found line %d, indent=%d" % (idx + 1, len(indent)))

block = [
    indent + 'test_code = ""',
    indent + 'oracle_kind = "none"',
    indent + 'try:',
    indent + '    if getattr(self, "_stg", None) is None:',
    indent + '        from scripts.strong_test_generator import StrongTestGenerator',
    indent + '        self._stg = StrongTestGenerator()',
    indent + '    test_code = self._stg.generate(code, description=h.text)',
    indent + '    if test_code:',
    indent + '        oracle_kind = "strong"',
    indent + 'except Exception:',
    indent + '    test_code = ""',
    indent + 'if not test_code and self.tg:',
    indent + '    test_code = self.tg.generate(code, description=h.text)',
    indent + '    if test_code:',
    indent + '        oracle_kind = "weak"',
]
lines[idx:idx + 1] = block
print("replaced test-generation with hybrid strong/weak oracle")

for j, ln in enumerate(lines):
    if 'reason = f"pytest=' in ln and "review=" in ln:
        lines[j] = ln.replace('reason = f"pytest=',
                              'reason = f"[{oracle_kind}] pytest=')
        print("annotated reason at line %d" % (j + 1))
        break

src.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written: %s (%d bytes)" % (src, src.stat().st_size))
