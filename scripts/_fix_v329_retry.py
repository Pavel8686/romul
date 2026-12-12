import ast
import re
from pathlib import Path

SL = Path("scripts/self_learning.py")
src = SL.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"lines: {len(lines)}")

# 1. Найти retry_unknown (отступ 4, внутри if __name__)
retry_start = None
for i, l in enumerate(lines):
    if l == "    def retry_unknown(self, limit=50):":
        retry_start = i
        break
assert retry_start is not None, "retry_unknown not found"
print(f"retry_unknown: {retry_start+1}")

# 2. Найти конец retry_unknown — до строки, где отступ < 4 и не пустая
retry_end = None
for j in range(retry_start + 1, len(lines)):
    if lines[j] and not lines[j].startswith("    ") and not lines[j].startswith("        "):
        retry_end = j
        break
if retry_end is None:
    retry_end = len(lines)
# Учесть пустые строки в конце
while retry_end > retry_start + 1 and not lines[retry_end - 1].strip():
    retry_end -= 1
print(f"retry_unknown end: {retry_end}")

# 3. Извлечь блок retry_unknown (без лишних пустых)
retry_block = lines[retry_start:retry_end]
# Убрать финальные пустые
while retry_block and not retry_block[-1].strip():
    retry_block.pop()

# 4. Найти конец класса SelfLearningLoop — до if __name__
class_start = None
for i, l in enumerate(lines):
    if l.startswith("class SelfLearningLoop:"):
        class_start = i
        break
assert class_start is not None, "class not found"
print(f"class: {class_start+1}")

# 5. Найти if __name__
main_start = None
for i, l in enumerate(lines):
    if l.startswith("if __name__"):
        main_start = i
        break
assert main_start is not None, "if __name__ not found"
print(f"if __name__: {main_start+1}")

# 6. Найти status() и его конец (до if __name__)
status_start = None
for i, l in enumerate(lines):
    if l.startswith("    def status(self):"):
        status_start = i
        break
assert status_start is not None, "status not found"
# Конец status — до if __name__ или def на 0/4 отступе
status_end = main_start  # status — последний метод до if __name__
print(f"status: {status_start+1}..{status_end}")

# 7. Собрать: 
#    - до status_end (включая status и пустые)
#    - retry_block (вставить в класс)
#    - пустая строка
#    - main_start..retry_start (if __name__ до retry_unknown)
#    - retry_end.. (после retry_unknown)
new_lines = (
    lines[:status_end]
    + [""]
    + retry_block
    + lines[status_end:retry_start]
    + lines[retry_end:]
)

# Убрать дубли пустых
cleaned = []
prev_empty = False
for l in new_lines:
    if not l.strip():
        if prev_empty:
            continue
        prev_empty = True
    else:
        prev_empty = False
    cleaned.append(l)

print(f"new lines: {len(cleaned)}")
assert 350 <= len(cleaned) <= 380, f"unexpected length: {len(cleaned)}"

SL.with_suffix(".py.bak_before_v329fix2").write_text(src, encoding="utf-8")
new_src = "\n".join(cleaned) + "\n"
SL.write_text(new_src, encoding="utf-8")
ast.parse(new_src)
print("self_learning.py SYNTAX OK")

# Проверка: retry_unknown внутри класса (отступ 4)
matches = re.findall(r"^    def retry_unknown", new_src, re.MULTILINE)
print(f"retry_unknown in class: {len(matches)}")
assert len(matches) == 1, "retry_unknown not in class"

# Проверка: retry_unknown до if __name__
pos_retry = new_src.find("    def retry_unknown")
pos_main = new_src.find("if __name__")
print(f"retry at {pos_retry}, main at {pos_main}")
assert pos_retry < pos_main, "retry_unknown after if __name__"
print("OK")
