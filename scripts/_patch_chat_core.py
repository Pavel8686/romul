# G:\Romul\scripts\_patch_chat_core.py
"""chat.py: /core (status | think | use | drop | consolidate)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "chat.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4216"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if '"/core"' in text:
    print("SKIP: /core уже есть")
    sys.exit(0)

ANCHOR = '        elif cmd == "/episodic":'
if ANCHOR not in text:
    print(f"ERROR: {ANCHOR!r} не найден")
    sys.exit(1)

idx = text.find(ANCHOR)
line_start = text.rfind("\n", 0, idx) + 1
indent = ANCHOR[:len(ANCHOR) - len(ANCHOR.lstrip())]  # 8
b = indent + "    "  # 12
b2 = b + "    "  # 16

CODE = (
    f'{indent}elif cmd == "/core":\n'
    f'{b}try:\n'
    f'{b2}from scripts.core_v2 import Core\n'
    f'{b2}core = Core()\n'
    f'{b2}sub = " ".join(args) if isinstance(args, list) else str(args).strip()\n'
    f'{b2}if not sub or sub == "status":\n'
    f'{b2}    import json\n'
    f'{b2}    print(json.dumps(core.status(), ensure_ascii=False, indent=2))\n'
    f'{b2}elif sub.startswith("think"):\n'
    f'{b2}    q = sub[5:].strip() if len(sub) > 5 else ""\n'
    f'{b2}    if not q:\n'
    f'{b2}        print("usage: /core think <question>")\n'
    f'{b2}    else:\n'
    f'{b2}        print(f"🤔 Qwen 32B + RAG + replay... ({{q[:60]}})")\n'
    f'{b2}        r = core.think(q, max_tokens=400)\n'
    f'{b2}        print(f"[chunks={{r[\'chunks\']}}, replay={{r[\'replay\']}}, category={{r[\'category\']}}]")\n'
    f'{b2}        print(r["answer"])\n'
    f'{b2}elif sub.startswith("use"):\n'
    f'{b2}    cat = sub[3:].strip()\n'
    f'{b2}    if not cat:\n'
    f'{b2}        print("usage: /core use <category>")\n'
    f'{b2}    elif core.use_adapter(cat):\n'
    f'{b2}        print(f"✅ active adapter: {{cat}}")\n'
    f'{b2}    else:\n'
    f'{b2}        print(f"⚠️ adapter not found: {{cat}}")\n'
    f'{b2}elif sub.startswith("drop"):\n'
    f'{b2}    cat = sub[4:].strip() or None\n'
    f'{b2}    if core.drop_adapter(cat):\n'
    f'{b2}        print(f"✅ adapter dropped")\n'
    f'{b2}    else:\n'
    f'{b2}        print(f"⚠️ adapter not found")\n'
    f'{b2}elif sub.startswith("consolidate"):\n'
    f'{b2}    cat = sub[11:].strip()\n'
    f'{b2}    if not cat:\n'
    f'{b2}        print("usage: /core consolidate <category>")\n'
    f'{b2}    else:\n'
    f'{b2}        print(f"🔄 consolidate {{cat}}: LoRA + EWC → в ядро...")\n'
    f'{b2}        r = core.consolidate(cat)\n'
    f'{b2}        import json\n'
    f'{b2}        print(json.dumps(r, ensure_ascii=False, indent=2))\n'
    f'{b2}else:\n'
    f'{b2}    print("usage: /core [status|think <q>|use <cat>|drop <cat>|consolidate <cat>]")\n'
    f'{b}except Exception as e:\n'
    f'{b2}print(f"[core] error: {{e}}")\n'
    f'{b2}import traceback\n'
    f'{b2}traceback.print_exc()\n'
)

text = text[:line_start] + CODE + text[line_start:]

# /help
HELP_ANCHORS = [
    '            print("  /episodic [n]     — последние N событий эволюции")',
    '            print("  /request-data <q> [--cat <c>] [--priority N] — запрос на данные")',
]
for ha in HELP_ANCHORS:
    if ha in text:
        NEW = ha + '\n' + \
              '            print("  /core [status|think <q>|use <cat>|drop <cat>|consolidate <cat>] — Ядро")'
        text = text.replace(ha, NEW, 1)
        print(f"  + /help (после {ha!r})")
        break

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: /core вставлен")