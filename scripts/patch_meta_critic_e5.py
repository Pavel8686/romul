# G:\Romul\scripts\patch_meta_critic_e5.py
"""Калибровка порогов MetaCritic для e5-base (было 0.3/0.7 → 0.25/0.50)."""
import sys, os
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

path = os.path.join(_ROOT, "scripts", "meta_critic.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# Бэкап
bak = path + ".bak.v420"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Замены (все варианты, чтобы не зависеть от точного синтаксиса)
replacements = [
    # Порог верхней границы (слишком похоже)
    ("score > 0.7", "score > 0.50"),
    ("score >= 0.7", "score >= 0.50"),
    ("0.7 > score", "0.50 > score"),
    # Порог нижней границы (слишком далеко)
    ("score > 0.3", "score > 0.25"),
    ("score >= 0.3", "score >= 0.25"),
    ("0.3 < score", "0.25 < score"),
    ("0.3 <= score", "0.25 <= score"),
    ("if 0.3 <", "if 0.25 <"),
    ("0.3 < score < 0.7", "0.25 < score < 0.50"),
]

changes = 0
for old, new in replacements:
    if old in text and old != new:
        text = text.replace(old, new)
        changes += 1
        print(f"  {old!r} -> {new!r}")

if changes == 0:
    print("НЕТ ИЗМЕНЕНИЙ — проверить вручную пороги в meta_critic.py")
else:
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"OK: {changes} замен применено")