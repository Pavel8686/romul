# G:\Romul\scripts\_patch_meta_critic_ports.py
"""meta_critic: пороги 0.05/0.50 → 0.920/0.940 (e5-base калибровка)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "meta_critic.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4211c"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

replacements = [
    ("if sim < 0.05:", "if sim < 0.920:"),
    ("if sim > 0.50:", "if sim > 0.940:"),
    ("Сходство 0.05-0.50 = «связаны, но разные» → перспективно.",
     "Сходство 0.920-0.940 = «связаны, но разные» → перспективно."),
    ("Сходство < 0.05 = «про разное» → бессмысленно.",
     "Сходство < 0.920 = «про разное» → бессмысленно."),
    ("Сходство > 0.50 = «одно и то же» → тривиально.",
     "Сходство > 0.940 = «одно и то же» → тривиально."),
]

changes = 0
for old, new in replacements:
    if old in text:
        text = text.replace(old, new)
        changes += 1
        print(f"  {old!r} -> {new!r}")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print(f"OK: {changes} замен применено")