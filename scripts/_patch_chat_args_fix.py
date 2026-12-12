# G:\Romul\scripts\_patch_chat_args_fix.py
"""chat.py: args — list, а не str. Фикс /tree (args.split) и /episodic (args.strip)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "chat.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4213args"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

changes = 0

# FIX 1: /tree — args.split() → " ".join(args).split()
OLD1 = '            parts = args.split()'
NEW1 = '            parts = " ".join(args).split() if isinstance(args, list) else str(args).split()'
if OLD1 in text:
    text = text.replace(OLD1, NEW1, 1)
    changes += 1
    print(f"  FIX1: /tree args.split → ' '.join(args).split")
else:
    print("  WARN1: /tree args.split не найден")

# FIX 2: /episodic — args.strip() → " ".join(args)
OLD2 = '            sub = args.strip()'
NEW2 = '            sub = " ".join(args) if isinstance(args, list) else str(args).strip()'
if OLD2 in text:
    text = text.replace(OLD2, NEW2, 1)
    changes += 1
    print(f"  FIX2: /episodic args.strip → ' '.join(args)")
else:
    print("  WARN2: /episodic args.strip не найден")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print(f"OK: {changes} замен применено")