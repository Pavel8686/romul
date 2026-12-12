# _merge_v3251b.py — V3.25.1b fix: min_chunks -> relevant filter
import ast
from pathlib import Path

RAG = Path("scripts/rag.py")
src = RAG.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"lines: {len(lines)}")

# Guards: ожидаем 401 строку, ключевые строки V3.25.1
assert len(lines) == 401, f"expected 401, got {len(lines)}"
# freshness_decay_days — в __init__
for i, l in enumerate(lines):
    if "self.freshness_decay_days = 365" in l:
        break
else:
    raise AssertionError("freshness_decay_days not found")
print(f"freshness_decay_days at line {i+1}")

# Найти блок min_chunks
min_chunks_idx = None
for i, l in enumerate(lines):
    if "if len(results) < self.min_chunks:" in l:
        min_chunks_idx = i
        break
assert min_chunks_idx is not None, "min_chunks block not found"
print(f"min_chunks block at line {min_chunks_idx+1}")

# Проверить контекст
assert "V3.25.1: явный отказ" in lines[min_chunks_idx-1], f"line {min_chunks_idx}: {lines[min_chunks_idx-1]!r}"
# Блок _no_answer: 7 строк после if
assert lines[min_chunks_idx+1].strip().startswith("return self._no_answer"), f"line {min_chunks_idx+2}: {lines[min_chunks_idx+1]!r}"

# Правка 1: __init__ + relevance_threshold
# Вставить после freshness_decay_days
new_lines = []
for l in lines:
    new_lines.append(l)
    if "self.freshness_decay_days = 365" in l:
        new_lines.append("        # V3.25.1b: порог релевантности (cosine distance)")
        new_lines.append("        self.relevance_threshold = 0.4")

# Правка 2: заменить блок min_chunks на relevant-фильтр
# Пересобрать: найти min_chunks снова в new_lines
final_lines = []
i = 0
while i < len(new_lines):
    if "if len(results) < self.min_chunks:" in new_lines[i]:
        # Пропустить 7 строк блока (if + return + 5 аргументов + закрывающая скобка)
        # Заменить на relevant-фильтр
        final_lines.append("        # V3.25.1b: явный отказ, если мало РЕЛЕВАНТНЫХ фрагментов")
        final_lines.append("        relevant = [r for r in results if r[\"distance\"] < self.relevance_threshold]")
        final_lines.append("        if len(relevant) < self.min_chunks:")
        final_lines.append("            return self._no_answer(")
        final_lines.append("                query,")
        final_lines.append("                f\"Слишком мало релевантных фрагментов ({len(relevant)} < {self.min_chunks}, \"")
        final_lines.append("                f\"distances: {[round(r['distance'], 2) for r in results[:3]]}).\",")
        final_lines.append("                partial_results=results,")
        final_lines.append("                search_query=search_query,")
        final_lines.append("                used_history=used_history,")
        final_lines.append("            )")
        # Пропустить старые 9 строк (if + return + 7 аргументов + закрывающая)
        # Считаем: if, return, query, f"Слишком..., partial, search_query, used_history, )
        i += 8
        continue
    final_lines.append(new_lines[i])
    i += 1

print(f"new lines: {len(final_lines)}")
assert 405 <= len(final_lines) <= 407, f"unexpected length: {len(final_lines)}"

# Backup
bak = Path("scripts/rag.py.bak_before_v3251b")
bak.write_text(src, encoding="utf-8")
print(f"backup: {bak}")

# Write
new_src = "\n".join(final_lines) + "\n"
RAG.write_text(new_src, encoding="utf-8")
print("written")

# Verify
ast.parse(new_src)
print("SYNTAX OK")
