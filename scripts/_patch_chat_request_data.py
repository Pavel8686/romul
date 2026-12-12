# G:\Romul\scripts\_patch_chat_request_data.py
"""chat.py: /request-data, /requests (RequestQueue)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "chat.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4215"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if '"/request-data"' in text:
    print("SKIP: /request-data уже есть")
    sys.exit(0)

# Якорь — /episodic (строка 258)
ANCHOR = '        elif cmd == "/episodic":'
if ANCHOR not in text:
    print(f"ERROR: {ANCHOR!r} не найден")
    sys.exit(1)

idx = text.find(ANCHOR)
line_start = text.rfind("\n", 0, idx) + 1
indent = ANCHOR[:len(ANCHOR) - len(ANCHOR.lstrip())]
b = indent + "    "  # 12

CODE = (
    f'{indent}elif cmd == "/request-data":\n'
    f'{b}try:\n'
    f'{b}    from scripts.request_queue import RequestQueue\n'
    f'{b}    rq = RequestQueue()\n'
    f'{b}    sub = " ".join(args) if isinstance(args, list) else str(args).strip()\n'
    f'{b}    if not sub:\n'
    f'{b}        print("usage: /request-data <query> [--cat <cat>] [--priority N]")\n'
    f'{b}    else:\n'
    f'{b}        cat, priority, query = "general", 3, sub\n'
    f'{b}        if "--cat" in sub:\n'
    f'{b}            parts = sub.split("--cat", 1)\n'
    f'{b}            query = parts[0].strip()\n'
    f'{b}            rest = parts[1].strip().split(maxsplit=1)\n'
    f'{b}            cat = rest[0] if rest else "general"\n'
    f'{b}        if "--priority" in query:\n'
    f'{b}            parts = query.split("--priority", 1)\n'
    f'{b}            query = parts[0].strip()\n'
    f'{b}            pr = parts[1].strip().split(maxsplit=1)[0] if parts[1].strip() else "3"\n'
    f'{b}            try:\n'
    f'{b}                priority = int(pr)\n'
    f'{b}            except ValueError:\n'
    f'{b}                pass\n'
    f'{b}        item = rq.add(query, category=cat, priority=priority, source="chat")\n'
    f'{b}        print(f"✅ Request добавлен: {{item[\'id\']}}")\n'
    f'{b}        print(f"   query: {{item[\'query\']}}")\n'
    f'{b}        print(f"   category: {{item[\'category\']}}, priority: {{item[\'priority\']}}, status: {{item[\'status\']}}")\n'
    f'{b}except Exception as e:\n'
    f'{b}    print(f"[request-data] error: {{e}}")\n'
    f'{b}elif cmd == "/requests":\n'
    f'{b}try:\n'
    f'{b}    from scripts.request_queue import RequestQueue\n'
    f'{b}    rq = RequestQueue()\n'
    f'{b}    sub = " ".join(args) if isinstance(args, list) else str(args).strip()\n'
    f'{b}    if sub == "--stats":\n'
    f'{b}        import json\n'
    f'{b}        print(json.dumps(rq.stats(), ensure_ascii=False, indent=2))\n'
    f'{b}    elif sub.startswith("--resolve"):\n'
    f'{b}        parts = sub.split(maxsplit=1)\n'
    f'{b}        if len(parts) < 2:\n'
    f'{b}            print("usage: /requests --resolve <id> [note]")\n'
    f'{b}        else:\n'
    f'{b}            rest = parts[1].strip().split(maxsplit=1)\n'
    f'{b}            req_id = rest[0]\n'
    f'{b}            note = rest[1] if len(rest) > 1 else ""\n'
    f'{b}            if rq.resolve(req_id, note=note):\n'
    f'{b}                print(f"✅ {{req_id}} → resolved")\n'
    f'{b}            else:\n'
    f'{b}                print(f"⚠️ {{req_id}} не найден")\n'
    f'{b}    elif sub == "--export markdown":\n'
    f'{b}        print(rq.export(fmt="markdown"))\n'
    f'{b}    else:\n'
    f'{b}        items = rq.list_pending(limit=20)\n'
    f'{b}        print(f"=== Pending: {{len(items)}} ===")\n'
    f'{b}        for x in items:\n'
    f'{b}            print(f"[{{x[\'id\']}}] p={{x[\'priority\']}} [{{x[\'category\']:10s}}] {{x[\'query\'][:60]}}")\n'
    f'{b}        print(f"\\nStats: {{rq.stats()}}")\n'
    f'{b}except Exception as e:\n'
    f'{b}    print(f"[requests] error: {{e}}")\n'
)

text = text[:line_start] + CODE + text[line_start:]

# /help
HELP_ANCHORS = [
    '            print("  /episodic [n]     — последние N событий эволюции")',
    '            print("  /sleep            — консолидация")',
]
for ha in HELP_ANCHORS:
    if ha in text:
        NEW = ha + '\n' + \
              '            print("  /request-data <q> [--cat <c>] [--priority N] — запрос на данные")' + '\n' + \
              '            print("  /requests [--stats|--resolve <id> <note>|--export markdown]")'
        text = text.replace(ha, NEW, 1)
        print(f"  + /help (после {ha!r})")
        break

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: /request-data, /requests вставлены")