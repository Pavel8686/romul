# G:\Romul\scripts\_patch_chat_core_cat.py
"""chat.py /core think <q> [--cat <cat>] (v2 — точный anchor)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "chat.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4221c2"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Проверка: уже есть --cat?
if '"--cat" in q' in text:
    print("SKIP: --cat в q уже есть")
    sys.exit(0)

# Ищем блок /core think (с "elif sub.startswith")
OLD = '''        elif sub.startswith("think"):
            q = sub[5:].strip() if len(sub) > 5 else ""
            if not q:
                print("usage: /core think <question>")
            else:
                print(f"🤔 Qwen 32B + RAG + replay... ({q[:60]})")
                r = core.think(q, max_tokens=400)
                print(f"[chunks={r['chunks']}, replay={r['replay']}, category={r['category']}]")
                print(r["answer"])'''

NEW = '''        elif sub.startswith("think"):
            q = sub[5:].strip() if len(sub) > 5 else ""
            cat = None
            if "--cat" in q:
                parts = q.split("--cat", 1)
                q = parts[0].strip()
                cat_parts = parts[1].strip().split(maxsplit=1)
                if cat_parts:
                    cat = cat_parts[0]
            if not q:
                print("usage: /core think <question> [--cat <cat>]")
            else:
                print(f"🤔 Qwen 32B + RAG + replay... ({q[:60]})")
                r = core.think(q, category=cat, max_tokens=400)
                print(f"[chunks={r['chunks']}, replay={r['replay']}, category={r['category']}]")
                print(r["answer"])'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — /core think не найден")
    # Показать текущий /core think
    idx = text.find('"/core"')
    if idx != -1:
        print("=== /core (первые 2000 символов) ===")
        print(text[idx:idx+2000])
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: /core think --cat")