# G:\Romul\scripts\_patch_chat_core_cat_v4.py
"""chat.py /core think <q> [--cat <cat>] — v4 (точный anchor 16 пробелов)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "chat.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4221c4"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Точный OLD (16 пробелов)
OLD = '''                elif sub.startswith("think"):
                    q = sub[5:].strip() if len(sub) > 5 else ""
                    if not q:
                        print("usage: /core think <question>")
                    else:
                        print(f"🤔 Qwen 32B + RAG + replay... ({q[:60]})")
                        r = core.think(q, max_tokens=400)
                        print(f"[chunks={r['chunks']}, replay={r['replay']}, category={r['category']}]")
                        print(r["answer"])'''

NEW = '''                elif sub.startswith("think"):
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
    print("НЕТ СОВПАДЕНИЙ — показать блок think (строки 335–350):")
    lines = text.split("\n")
    for i in range(334, min(352, len(lines))):
        print(f"  {i+1}: {lines[i]!r}")
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: /core think --cat (v4)")