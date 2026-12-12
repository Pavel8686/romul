# G:\Romul\scripts\_patch_fitness_finance_v4211.py
"""fitness_finance: reject → nov=0.5 (нейтрально, без штрафа)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "evolution_engine.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4211f"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Заменить штраф 0.5 на нейтральное nov=0.5
OLD = '''        fitness = 0.6 * consistency + 0.4 * novelty
        if meta_action == "reject":
            fitness *= 0.5
        return round(fitness, 4), f"cons={consistency:.2f} nov={novelty:.2f} {meta_action}"'''

NEW = '''        # V4.21.1b: reject → nov=0.5 (нейтрально), не штраф
        if meta_action == "reject":
            novelty = 0.5
        fitness = 0.6 * consistency + 0.4 * novelty
        return round(fitness, 4), f"cons={consistency:.2f} nov={novelty:.2f} {meta_action}"'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — показать текущий fitness_finance:")
    import re
    m = re.search(r"def fitness_finance.*?return.*?\n", text, re.DOTALL)
    if m:
        print(m.group(0)[:800])
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: fitness_finance — reject → nov=0.5 (без штрафа)")