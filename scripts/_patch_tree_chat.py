# G:\Romul\scripts\_patch_tree_chat.py
"""Добавляет /tree в chat.py (перед /sleep, строго как elif)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "chat.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4202tree"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Проверка, что /tree ещё нет
if '"/tree"' in text:
    print("SKIP: /tree уже есть")
    sys.exit(0)

# Anchor — строка с /sleep
ANCHOR_CANDIDATES = [
    'elif cmd == "/sleep":',
    'if cmd == "/sleep":',
]

anchor = None
for a in ANCHOR_CANDIDATES:
    if a in text:
        anchor = a
        break

if anchor is None:
    print("ERROR: /sleep не найден. Пришли Select-String")
    sys.exit(1)

# Найти отступ anchor
idx = text.find(anchor)
line_start = text.rfind("\n", 0, idx) + 1
indent = text[line_start:idx]  # отступ (например, "        ")
body_indent = indent + "    "  # +4 для body

# Код /tree (нормализованный под indent)
TREE_CODE = (
    f'{indent}elif cmd == "/tree":\n'
    f'{body_indent}from scripts.knowledge_tree import KnowledgeTree\n'
    f'{body_indent}kt = KnowledgeTree()\n'
    f'{body_indent}parts = args.split()\n'
    f'{body_indent}if not parts:\n'
    f'{body_indent}    print("usage: /tree evolve <cat> [gen] | status <cat> | retry-failed <cat>")\n'
    f'{body_indent}elif parts[0] == "evolve" and len(parts) >= 2:\n'
    f'{body_indent}    cat = parts[1]\n'
    f'{body_indent}    gen = int(parts[2]) if len(parts) > 2 else 2\n'
    f'{body_indent}    print(kt.evolve(cat, gen))\n'
    f'{body_indent}elif parts[0] == "status" and len(parts) >= 2:\n'
    f'{body_indent}    print(kt.status(parts[1]))\n'
    f'{body_indent}elif parts[0] == "retry-failed" and len(parts) >= 2:\n'
    f'{body_indent}    print(kt.retry_failed(parts[1]))\n'
    f'{body_indent}else:\n'
    f'{body_indent}    print("usage: /tree evolve <cat> [gen] | status <cat> | retry-failed <cat>")\n'
)

# Вставить ПЕРЕД anchor
text = text[:line_start] + TREE_CODE + text[line_start:]

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print(f"OK: /tree вставлен перед {anchor!r}")