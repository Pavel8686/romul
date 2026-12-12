# G:\Romul\scripts\_patch_unknown_requests_v3.py
"""UnknownMemory.add: + RequestQueue.add (content, не data)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "unknown_memory.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4215u2"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if "request_queue" in text:
    print("SKIP: request_queue уже есть")
    sys.exit(0)

# Найти add() и его return
m = re.search(r"(    def add\([^)]*\):.*?)(\n    def )", text, re.DOTALL)
if not m:
    print("ERROR: add() не найден")
    sys.exit(1)

METHOD = m.group(1)
print(f"=== add() длина: {len(METHOD)} символов ===")
print(f"=== последние 400 символов add() ===")
print(repr(METHOD[-400:]))

# Найти "return" в конце метода
ret_match = re.search(r"\n(        return [^\n]+)\n", METHOD)
if not ret_match:
    print("\nERROR: return не найден в add(). Пришли последние 400 символов — дам точный патч.")
    sys.exit(2)

print(f"\n=== найден return: {ret_match.group(1)!r} ===")

# Вставить RequestQueue.add ПЕРЕД return
RQ_CODE = '''
        # V4.21.5: добавить в RequestQueue (активное обучение)
        try:
            from scripts.request_queue import RequestQueue
            cat = "general"
            if notes and isinstance(notes, list):
                for n in notes:
                    if isinstance(n, str) and n.startswith("category:"):
                        cat = n.split(":", 1)[1].strip()
                        break
            if content:
                RequestQueue().add(content, category=cat, priority=2, source=f"unknown:{source}")
        except Exception as _e:
            print(f"[UnknownMemory] RequestQueue error: {_e}")
'''

# Заменить return на RQ_CODE + return
new_method = METHOD[:ret_match.start()] + "\n" + RQ_CODE + "\n" + METHOD[ret_match.start():]

text = text[:m.start(1)] + new_method + text[m.end(1):]

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("\nOK: UnknownMemory.add → RequestQueue.add(content)")