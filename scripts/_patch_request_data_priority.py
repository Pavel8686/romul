# G:\Romul\scripts\_patch_request_data_priority.py
"""chat.py: /request-data — парсить --priority из исходного sub (до --cat)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "chat.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4215p"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Найти блок /request-data (от elif до следующего elif)
import re
m = re.search(
    r'(        elif cmd == "/request-data":\n.*?)(        elif cmd == "/requests":)',
    text, re.DOTALL,
)
if not m:
    print("ERROR: /request-data блок не найден")
    sys.exit(1)

OLD_BLOCK = m.group(1)

NEW_BLOCK = '''        elif cmd == "/request-data":
            try:
                from scripts.request_queue import RequestQueue
                rq = RequestQueue()
                sub = " ".join(args) if isinstance(args, list) else str(args).strip()
                if not sub:
                    print("usage: /request-data <query> [--cat <cat>] [--priority N]")
                else:
                    # V4.21.5p: парсить --priority ДО --cat (из исходного sub)
                    cat, priority, query = "general", 3, sub
                    # 1) --priority N
                    if "--priority" in sub:
                        parts = sub.split("--priority", 1)
                        query = parts[0].strip()
                        rest_parts = parts[1].strip().split(maxsplit=1)
                        if rest_parts:
                            try:
                                priority = int(rest_parts[0])
                            except ValueError:
                                pass
                            # остаток после priority — снова query
                            if len(rest_parts) > 1:
                                query = (query + " " + rest_parts[1]).strip()
                    # 2) --cat <cat> (из query после priority)
                    if "--cat" in query:
                        parts = query.split("--cat", 1)
                        query = parts[0].strip()
                        rest_parts = parts[1].strip().split(maxsplit=1)
                        cat = rest_parts[0] if rest_parts else "general"
                        if len(rest_parts) > 1:
                            query = (query + " " + rest_parts[1]).strip()
                    # 3) убрать хвостовые --
                    query = query.replace("--", "").strip()
                    item = rq.add(query, category=cat, priority=priority, source="chat")
                    print(f"✅ Request добавлен: {item['id']}")
                    print(f"   query: {item['query']}")
                    print(f"   category: {item['category']}, priority: {item['priority']}, status: {item['status']}")
            except Exception as e:
                print(f"[request-data] error: {e}")
'''

text = text.replace(OLD_BLOCK, NEW_BLOCK, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: /request-data --priority парсится из исходного sub")