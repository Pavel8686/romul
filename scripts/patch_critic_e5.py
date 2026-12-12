# G:\Romul\scripts\patch_critic_e5.py
"""Патч Critic: отключить для coding, пороги 0.13/0.10 для finance (e5-base)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "critic.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v420_1"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Показать текущий блок judge
m = re.search(r"(?ms)^(\s*)def judge\([^)]*\):.*?(?=^\1def |\Z)", text)
if not m:
    print("ERROR: не удалось найти блок judge")
    sys.exit(1)

print(f"Найден judge: {len(m.group(0))} символов, отступ {len(m.group(1))}")

# Новый блок judge (тело заменяется)
indent = m.group(1)
JUDGE_NEW = f'''{indent}def judge(self, question, category="general"):
{indent}    if category == "coding":
{indent}        return {{"novelty": 0.0, "action": "answer",
{indent}                "reason": "coding — pytest проверит"}}
{indent}    nov = self.novelty(question, category)
{indent}    if nov > 0.13:
{indent}        return {{"novelty": nov, "action": "learn",
{indent}                "reason": f"novelty={{nov:.3f}} > 0.13"}}
{indent}    if nov > 0.10:
{indent}        return {{"novelty": nov, "action": "answer_cautious",
{indent}                "reason": f"novelty={{nov:.3f}} > 0.10"}}
{indent}    return {{"novelty": nov, "action": "answer",
{indent}            "reason": f"novelty={{nov:.3f}} <= 0.10"}}
'''

text = text[:m.start()] + JUDGE_NEW + text[m.end():]

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: judge заменён (coding → answer, finance 0.13/0.10)")