# _merge_v3252b.py — V3.25.2b fix: punctuation in _assess_relevance + _assess_completeness 2.0
import ast
import re
from pathlib import Path

SR = Path("scripts/self_reflection.py")
src = SR.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"lines: {len(lines)}")

# Guards
assert 320 <= len(lines) <= 340, f"unexpected length: {len(lines)}"
# _assess_relevance — есть
rel_idx = None
for i, l in enumerate(lines):
    if l.startswith("    def _assess_relevance(self, question, answer, sources):"):
        rel_idx = i
        break
assert rel_idx is not None, "_assess_relevance not found"
print(f"_assess_relevance at line {rel_idx+1}")

# _assess_completeness — есть
comp_idx = None
for i, l in enumerate(lines):
    if l.startswith("    def _assess_completeness(self, question, answer):"):
        comp_idx = i
        break
assert comp_idx is not None, "_assess_completeness not found"
print(f"_assess_completeness at line {comp_idx+1}")

# Найти концы методов: следующая строка "    def " после каждого
def find_method_end(lines, start_idx):
    for j in range(start_idx + 1, len(lines)):
        if lines[j].startswith("    def ") or lines[j].startswith("    # ====") and j > start_idx + 2:
            return j
    return len(lines)

rel_end = find_method_end(lines, rel_idx)
comp_end = find_method_end(lines, comp_idx)
print(f"_assess_relevance: {rel_idx+1}..{rel_end}")
print(f"_assess_completeness: {comp_idx+1}..{comp_end}")

# Новый _assess_relevance
new_rel = [
    "    def _assess_relevance(self, question, answer, sources):",
    '        """V3.25.2b: релевантность — совпадение слов (без пунктуации) + источники."""',
    "        import re",
    "        stop = {\"что\", \"как\", \"где\", \"когда\", \"почему\", \"это\", \"в\", \"на\", \"и\", \"или\", \"не\", \"такое\"}",
    "        q_words = {w for w in re.findall(r'\\w+', question.lower()) if w not in stop and len(w) > 2}",
    "        a_words = {w for w in re.findall(r'\\w+', answer.lower()) if w not in stop and len(w) > 2}",
    "        if q_words:",
    "            overlap = len(q_words & a_words) / len(q_words)",
    "        else:",
    "            overlap = 0.5",
    "        word_score = min(1.0, overlap * 1.5)",
    "        source_bonus = 1.0 if sources else 0.5",
    "        relevance = round(word_score * 0.6 + source_bonus * 0.4, 3)",
    "        return {",
    '            "word_overlap": round(overlap, 3),',
    '            "word_score": round(word_score, 3),',
    '            "source_bonus": source_bonus,',
    '            "overall": relevance,',
    "        }",
    "",
]

# Новый _assess_completeness (V3.25.2)
new_comp = [
    "    def _assess_completeness(self, question, answer):",
    '        """V3.25.2b: полнота — длина + ключевые слова (без пунктуации) + детали."""',
    "        import re",
    "        # 1. Длина ответа",
    "        length = len(answer)",
    "        length_score = min(1.0, length / 200)",
    "        # 2. Ключевые слова (без пунктуации)",
    "        def clean_words(text):",
    "            return set(re.findall(r'\\w+', text.lower()))",
    '        stop = {"что", "как", "где", "когда", "почему", "это", "в", "на", "и", "или", "не", "такое", "для"}',
    "        q_words = clean_words(question) - stop",
    "        a_words = clean_words(answer)",
    "        if q_words:",
    "            overlap = len(q_words & a_words) / len(q_words)",
    "        else:",
    "            overlap = 0.5",
    "        keyword_score = min(1.0, overlap * 2)",
    "        # 3. Детали (числа, проценты, даты)",
    "        detail_score = 1.0 if re.search(r'\\d+', answer) else 0.5",
    "        # 4. Общая",
    "        completeness = round((length_score * 0.3 + keyword_score * 0.5 + detail_score * 0.2), 3)",
    "        return {",
    '            "length": length,',
    '            "length_score": round(length_score, 3),',
    '            "keyword_overlap": round(overlap, 3),',
    '            "keyword_score": round(keyword_score, 3),',
    '            "detail_score": round(detail_score, 3),',
    '            "overall": completeness,',
    "        }",
    "",
]

# Собрать: до _assess_relevance, новый _assess_relevance, между rel_end и comp_idx, новый _assess_completeness, после comp_end
new = []
new += lines[:rel_idx]
new += new_rel
new += lines[rel_end:comp_idx]
new += new_comp
new += lines[comp_end:]

print(f"new lines: {len(new)}")
assert 320 <= len(new) <= 360, f"unexpected new length: {len(new)}"

# Backup
bak = Path("scripts/self_reflection.py.bak_before_v3252b")
bak.write_text(src, encoding="utf-8")
print(f"backup: {bak}")

# Write
new_src = "\n".join(new) + "\n"
SR.write_text(new_src, encoding="utf-8")
print("written")

# Verify
ast.parse(new_src)
print("SYNTAX OK")
