# G:\Romul\scripts\_patch_v4202_fixes.py
"""v4.20.2 fixes: strip 'Гипотеза:', random.sample(queries), retry_failed threshold."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "evolution_engine.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4202"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# --- FIX 1: strip "Гипотеза:" в _seed_population ---
# Найти: text = self._llm(prompt, 0.7) or f"Гипотеза по {q}"
OLD1 = '            text = self._llm(prompt, 0.7) or f"Гипотеза по {q}"'
NEW1 = '            text = self._llm(prompt, 0.7) or f"Гипотеза по {q}"\n            text = text.replace("Гипотеза:", "").strip()'
if OLD1 in text:
    text = text.replace(OLD1, NEW1, 1)
    print("  FIX1: strip 'Гипотеза:'")
else:
    print("  WARN1: _seed_population text не найден")

# --- FIX 2: random.sample(queries) ---
OLD2 = '        for q in queries[:size]:'
NEW2 = '        import random as _rnd\n        _qs = _rnd.sample(queries, min(size, len(queries)))\n        for q in _qs:'
if OLD2 in text:
    text = text.replace(OLD2, NEW2, 1)
    print("  FIX2: random.sample(queries)")
else:
    print("  WARN2: 'for q in queries[:size]' не найден")

# --- FIX 3: retry_failed threshold по категории ---
OLD3 = '        retried = 0\n        promoted = 0'
NEW3 = '        threshold = 0.7 if category == "coding" else 0.5\n        retried = 0\n        promoted = 0'
if OLD3 in text:
    text = text.replace(OLD3, NEW3, 1)
    print("  FIX3a: retry_failed threshold")
else:
    print("  WARN3a: retried/promoted не найдены")

OLD3b = '            if f >= 0.5:'
NEW3b = '            if f >= threshold:'
if OLD3b in text:
    text = text.replace(OLD3b, NEW3b, 1)
    print("  FIX3b: retry f >= threshold")
else:
    print("  WARN3b: 'if f >= 0.5' не найден")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: v4.20.2 fixes применены")