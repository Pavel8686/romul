# _merge_v3253.py — V3.25.3: /reflect с 4 критериями
import ast
from pathlib import Path

CHAT = Path("scripts/chat.py")
src = CHAT.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"lines: {len(lines)}")

# Guards
assert 900 <= len(lines) <= 940, f"unexpected length: {len(lines)}"
assert lines[388] == '        elif cmd == "/reflect":', f"389: {lines[388]!r}"
assert lines[395].strip().startswith("reflection = self.reflection.reflect("), f"396: {lines[395]!r}"
assert lines[403].strip().startswith('print(f"  Рекомендации:'), f"404: {lines[403]!r}"

# Найти точные границы: 389 (elif /reflect) .. 404 (print Рекомендации)
start = 388  # 0-based = 1-based 389
end = 404    # 0-based = 1-based 405 (exclusive)
assert lines[start].strip() == 'elif cmd == "/reflect":', f"start: {lines[start]!r}"
assert "Рекомендации" in lines[end-1], f"end-1: {lines[end-1]!r}"

# Новый блок
new_block = [
    '        elif cmd == "/reflect":',
    '            if not args:',
    '                print("Использование: /reflect <вопрос>")',
    '                return',
    '            question = " ".join(args)',
    '            # V3.20: история в RAG',
    '            result = self.rag.answer(question, history=list(self.history))',
    '            # V3.25.3: передаём sources для relevance/accuracy',
    '            sources = [c["source"] for c in result.get("citations", [])]',
    '            reflection = self.reflection.reflect(',
    '                question=question,',
    '                answer=result["answer"],',
    '                confidence=result["confidence"],',
    '                sources=sources,',
    '            )',
    '            # V3.25.3: 4 критерия',
    '            print(f"  Quality: {reflection[\'quality_score\']}")',
    '            print(f"  Релевантность: {reflection[\'relevance\'][\'overall\']}")',
    '            print(f"  Полнота: {reflection[\'completeness\'][\'overall\']}")',
    '            print(f"  Точность: {reflection[\'accuracy\'][\'overall\']}")',
    '            print(f"  Стиль: {reflection[\'style\'][\'overall\']}")',
    '            print(f"  Уверенность: {reflection[\'confidence_score\']}")',
    '            print(f"  Рекомендации: {reflection[\'improvements\']}")',
]

new = lines[:start] + new_block + lines[end:]
print(f"new lines: {len(new)}")
assert 900 <= len(new) <= 960, f"unexpected new length: {len(new)}"

# Backup
bak = Path("scripts/chat.py.bak_before_v3253")
bak.write_text(src, encoding="utf-8")
print(f"backup: {bak}")

# Write
new_src = "\n".join(new) + "\n"
CHAT.write_text(new_src, encoding="utf-8")
print("written")

# Verify
ast.parse(new_src)
print("SYNTAX OK")
