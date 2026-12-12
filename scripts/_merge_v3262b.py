# _merge_v3262b.py — V3.26.2b: дозаполнение chat.py
import ast
from pathlib import Path

CHAT = Path("scripts/chat.py")
src = CHAT.read_text(encoding="utf-8")
lines = src.splitlines()
print(f"lines: {len(lines)}")

# Guards (только ключевые строки — длина 961)
assert lines[39] == "from adapter_trainer import AdapterTrainer", f"40: {lines[39]!r}"
assert lines[82] == "        self.adapter_trainer = AdapterTrainer(self.root)", f"83: {lines[82]!r}"
assert 'chat.scheduler.add_job("inbox_scan", 300, _scan_with_log)' in lines[944], f"945: {lines[944]!r}"

# 1. Импорт после 40
import_block = ["from goals import GoalManager", ""]

# 2. __init__ после 83
init_block = ["        self.goals = GoalManager(self.root)  # V3.26.2"]

# 3. scheduler после 945
sched_block = ['        chat.scheduler.add_job("check_goals", 86400, chat.goals.check_daily)  # V3.26.2']

new = []
new += lines[:40]           # 1-40
new += import_block         # + import
new += lines[40:83]         # 41-83
new += init_block           # + self.goals
new += lines[83:945]        # 84-945
new += sched_block          # + check_goals
new += lines[945:]          # 946-end

print(f"new lines: {len(new)}")
assert 965 <= len(new) <= 975, f"unexpected new length: {len(new)}"

bak = CHAT.with_suffix(".py.bak_before_v3262b")
bak.write_text(src, encoding="utf-8")
print(f"backup: {bak}")

new_src = "\n".join(new) + "\n"
CHAT.write_text(new_src, encoding="utf-8")
print("written")

ast.parse(new_src)
print("SYNTAX OK")
