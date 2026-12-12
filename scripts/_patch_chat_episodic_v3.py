# G:\Romul\scripts\_patch_chat_episodic_v3.py
"""chat.py: /episodic (ПРАВИЛЬНЫЙ отступ — из ANCHOR)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "chat.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4213e2"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if '"/episodic"' in text:
    print("SKIP: /episodic уже есть")
    sys.exit(0)

ANCHOR = '        elif cmd == "/sleep":'
if ANCHOR not in text:
    print("ERROR: /sleep не найден")
    sys.exit(1)

idx = text.find(ANCHOR)
line_start = text.rfind("\n", 0, idx) + 1

# ПРАВИЛЬНЫЙ отступ — из ANCHOR (8 пробелов)
indent = ANCHOR[:len(ANCHOR) - len(ANCHOR.lstrip())]
b = indent + "    "  # 12
print(f"  indent: {len(indent)} пробелов, body: {len(b)}")

EPISODIC_CODE = (
    f'{indent}elif cmd == "/episodic":\n'
    f'{b}try:\n'
    f'{b}    from scripts.episodic_memory import EpisodicMemory\n'
    f'{b}    ep = EpisodicMemory()\n'
    f'{b}    sub = args.strip()\n'
    f'{b}    if sub == "--clear":\n'
    f'{b}        n = ep.clear()\n'
    f'{b}        print(f"Очищено: {{n}} событий")\n'
    f'{b}    elif sub == "--stats":\n'
    f'{b}        import json\n'
    f'{b}        print(json.dumps(ep.stats(), ensure_ascii=False, indent=2))\n'
    f'{b}    elif sub.startswith("--export"):\n'
    f'{b}        fmt = "markdown" if "markdown" in sub else "json"\n'
    f'{b}        print(ep.export(fmt=fmt))\n'
    f'{b}    elif sub.startswith("--cat"):\n'
    f'{b}        parts = sub.split(maxsplit=1)\n'
    f'{b}        cat = parts[1].strip() if len(parts) > 1 else "general"\n'
    f'{b}        items = ep.by_category(cat, n=20)\n'
    f'{b}        print(f"=== {{cat}} ({{len(items)}} событий) ===")\n'
    f'{b}        for e in items:\n'
    f'{b}            print(f"[{{e[\'ts_iso\']}}] {{e[\'event\']:20s}} {{e[\'outcome\']}}")\n'
    f'{b}    else:\n'
    f'{b}        n = int(sub) if sub.isdigit() else 10\n'
    f'{b}        items = ep.recent(n=n)\n'
    f'{b}        print(f"=== последние {{len(items)}} событий ===")\n'
    f'{b}        for e in items:\n'
    f'{b}            print(f"[{{e[\'ts_iso\']}}] {{e[\'event\']:20s}} ({{e[\'category\']:10s}}) {{e[\'outcome\']}}")\n'
    f'{b}        print(f"\\nВсего: {{ep.stats()[\'total\']}} событий")\n'
    f'{b}except Exception as e:\n'
    f'{b}    print(f"[episodic] error: {{e}}")\n'
    f'{b}    import traceback\n'
    f'{b}    traceback.print_exc()\n'
)

text = text[:line_start] + EPISODIC_CODE + text[line_start:]

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: /episodic вставлен (правильный отступ)")