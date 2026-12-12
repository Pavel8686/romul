# G:\Romul\scripts\_patch_chat_request_data_v2.py
"""chat.py: /request-data, /requests (RequestQueue) — правильная elif-цепочка."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "chat.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4215b"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if '"/request-data"' in text:
    print("SKIP: /request-data уже есть")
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
b3 = b2 + "    "  # 20

CODE = (
    # /request-data
    f'{indent}elif cmd == "/request-data":\n'
    f'{b}try:\n'
    f'{b2}from scripts.request_queue import RequestQueue\n'
    f'{b2}rq = RequestQueue()\n'
    f'{b2}sub = " ".join(args) if isinstance(args, list) else str(args).strip()\n'
    f'{b2}if not sub:\n'
    f'{b2}    print("usage: /request-data <query> [--cat <cat>] [--priority N]")\n'
    f'{b2}else:\n'
    f'{b3}cat, priority, query = "general", 3, sub\n'
    f'{b3}if "--cat" in sub:\n'
    f'{b3}    parts = sub.split("--cat", 1)\n'
    f'{b3}    query = parts[0].strip()\n'
    f'{b3}    rest = parts[1].strip().split(maxsplit=1)\n'
    f'{b3}    cat = rest[0] if rest else "general"\n'
    f'{b3}if "--priority" in query:\n'
    f'{b3}    parts = query.split("--priority", 1)\n'
    f'{b3}    query = parts[0].strip()\n'
    f'{b3}    pr = parts[1].strip().split(maxsplit=1)[0] if parts[1].strip() else "3"\n'
    f'{b3}    try:\n'
    f'{b3}        priority = int(pr)\n'
    f'{b3}    except ValueError:\n'
    f'{b3}        pass\n'
    f'{b3}item = rq.add(query, category=cat, priority=priority, source="chat")\n'
    f'{b3}print(f"✅ Request добавлен: {{item[\'id\']}}")\n'
    f'{b3}print(f"   query: {{item[\'query\']}}")\n'
    f'{b3}print(f"   category: {{item[\'category\']}}, priority: {{item[\'priority\']}}, status: {{item[\'status\']}}")\n'
    f'{b}except Exception as e:\n'
    f'{b2}print(f"[request-data] error: {{e}}")\n'
    # /requests — ОТДЕЛЬНЫЙ elif, со своим try/except
    f'{indent}elif cmd == "/requests":\n'
    f'{b}try:\n'
    f'{b2}from scripts.request_queue import RequestQueue\n'
    f'{b2}rq = RequestQueue()\n'
    f'{b2}sub = " ".join(args) if isinstance(args, list) else str(args).strip()\n'
    f'{b2}if sub == "--stats":\n'
    f'{b2}    import json\n'
    f'{b2}    print(json.dumps(rq.stats(), ensure_ascii=False, indent=2))\n'
    f'{b2}elif sub.startswith("--resolve"):\n'
    f'{b2}    parts = sub.split(maxsplit=1)\n'
    f'{b2}    if len(parts) < 2:\n'
    f'{b2}        print("usage: /requests --resolve <id> [note]")\n'
    f'{b2}    else:\n'
    f'{b2}        rest = parts[1].strip().split(maxsplit=1)\n'
    f'{b2}        req_id = rest[0]\n'
    f'{b2}        note = rest[1] if len(rest) > 1 else ""\n'
    f'{b2}        if rq.resolve(req_id, note=note):\n'
    f'{b2}            print(f"✅ {{req_id}} → resolved")\n'
    f'{b2}        else:\n'
    f'{b2}            print(f"⚠️ {{req_id}} не найден")\n'
    f'{b2}elif sub == "--export markdown":\n'
    f'{b2}    print(rq.export(fmt="markdown"))\n'
    f'{b2}else:\n'
    f'{b2}    items = rq.list_pending(limit=20)\n'
    f'{b2}    print(f"=== Pending: {{len(items)}} ===")\n'
    f'{b2}    for x in items:\n'
    f'{b2}        print(f"[{{x[\'id\']}}] p={{x[\'priority\']}} [{{x[\'category\']:10s}}] {{x[\'query\'][:60]}}")\n'
    f'{b2}    print(f"\\nStats: {{rq.stats()}}")\n'
    f'{b}except Exception as e:\n'
    f'{b2}print(f"[requests] error: {{e}}")\n'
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
print("OK: /request-data, /requests вставлены (с try/except внутри elif)")