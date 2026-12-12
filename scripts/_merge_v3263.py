# _merge_v3263.py — V3.26.3: check_daily при старте + /goals check
import ast
from pathlib import Path

CHAT = Path("scripts/chat.py")
src = CHAT.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"lines: {len(lines)}")

# Guards
assert 960 <= len(lines) <= 970, f"unexpected length: {len(lines)}"
assert 'if __name__ == "__main__":' in lines[915], f"916: {lines[915]!r}"
assert 'chat.run()' in lines[960], f"961: {lines[960]!r}"
# /goals stats
stats_idx = None
for i, l in enumerate(lines):
    if 'elif args[0] == "stats":' in l and i < 500:
        stats_idx = i
        break
assert stats_idx is not None, "/goals stats not found"
print(f"/goals stats at line {stats_idx+1}")

# Правка 1: check_daily при старте (после 959, перед try)
check_daily_block = [
    "    # V3.26.3: проверка просроченных целей при старте",
    "    try:",
    "        _goals_check = chat.goals.check_daily()",
    "        if _goals_check.get(\"overdue\", 0) > 0:",
    "            print(f\"  ⚠️ Просроченных целей: {_goals_check['overdue']}\")",
    "    except Exception as e:",
    "        print(f\"  Goals: ошибка check_daily: {e}\")",
    "",
]

# Правка 2: /goals check (после stats, перед else)
goals_check_block = [
    '            elif args[0] == "check":',
    '                r = self.goals.check_daily()',
    '                print(f"  Проверка целей: overdue={r.get(\'overdue\', 0)}, total={r.get(\'total\', 0)}")',
]

# Собрать: до 959 (0-based 958), check_daily, 959..stats_idx+1, goals_check, stats_idx+1..end
# Найти, где stats заканчивается: после stats — else: (445-446)
# Проще: вставить goals_check после stats (stats_idx + 1) — но stats — одна строка print
# После stats идёт else: (строка 445). Вставим между stats и else.

# Соберём: lines[:959] + check_daily_block + lines[959:]
# Потом: вставить goals_check после stats (но stats в new — сдвинулся!)
# Лучше: сначала goals_check, потом check_daily

# 1) Вставить goals_check после stats
new1 = []
for i, l in enumerate(lines):
    new1.append(l)
    if i == stats_idx and 'elif args[0] == "stats":' in l:
        # stats — одна строка print, поэтому вставляем после следующей (print)
        pass
# Найти строку print после stats
stats_print_idx = stats_idx + 1
assert 'print(f"  Статистика целей' in lines[stats_print_idx], f"{stats_print_idx+1}: {lines[stats_print_idx]!r}"

new1 = []
new1 += lines[:stats_print_idx + 1]   # до print stats включительно
new1 += goals_check_block              # + /goals check
new1 += lines[stats_print_idx + 1:]    # остальное

# 2) Вставить check_daily при старте (после 959 в new1 — сдвинулось)
# Найти "chat.run()" в new1
run_idx = None
for i, l in enumerate(new1):
    if 'chat.run()' in l:
        run_idx = i
        break
assert run_idx is not None, "chat.run() not found in new1"
# Вставить перед try (за 1 строку до run_idx, т.к. try: на строке run_idx - 1)
# Проверим: new1[run_idx - 2] = "" (пустая), new1[run_idx - 1] = "    try:"
assert new1[run_idx - 1].strip() == "try:", f"{run_idx}: {new1[run_idx - 1]!r}"

new2 = []
new2 += new1[:run_idx - 1]         # до try
new2 += check_daily_block          # + check_daily
new2 += new1[run_idx - 1:]         # try + run + finally

print(f"new lines: {len(new2)}")
assert 970 <= len(new2) <= 985, f"unexpected new length: {len(new2)}"

# Backup
bak = CHAT.with_suffix(".py.bak_before_v3263")
bak.write_text(src, encoding="utf-8")
print(f"backup: {bak}")

# Write
new_src = "\n".join(new2) + "\n"
CHAT.write_text(new_src, encoding="utf-8")
print("written")

# Verify
ast.parse(new_src)
print("SYNTAX OK")
