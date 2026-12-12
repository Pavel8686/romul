# _merge_v329b.py — только chat.py: /learn retry-unknown
import ast
from pathlib import Path

CHAT = Path("scripts/chat.py")
src = CHAT.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"chat.py: {len(lines)}")

# Guards
assert lines[337] == '        elif cmd == "/learn":', f"338: {lines[337]!r}"
assert 'elif sub == "stop":' in lines[347], f"348: {lines[347]!r}"
assert "Self-Learning остановлен" in lines[349], f"350: {lines[349]!r}"

# Вставить после 350 (0-based 349)
insert_idx = 349
new_lines = [
    '            elif sub == "retry-unknown":',
    '                limit = int(args[1]) if len(args) > 1 else 50',
    '                print(f"Запуск retry_unknown (limit={limit})...")',
    '                r = self.self_learning.retry_unknown(limit=limit)',
    '                print(f"  Результат: {r}")',
]

new = lines[:insert_idx + 1] + new_lines + lines[insert_idx + 1:]
print(f"new chat.py: {len(new)}")
assert 1000 <= len(new) <= 1015, f"unexpected new length: {len(new)}"

CHAT.with_suffix(".py.bak_before_v329b").write_text(src, encoding="utf-8")
new_src = "\n".join(new) + "\n"
CHAT.write_text(new_src, encoding="utf-8")
ast.parse(new_src)
print("chat.py SYNTAX OK")
