# G:\Romul\scripts\_patch_select_threshold.py
"""Фикс select: порог threshold параметром (0.7 coding, 0.5 finance)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "evolution_engine.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v420i"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# --- Фикс 1: select — threshold параметром ---
OLD1 = '''    def select(
        self,
        population: list[Hypothesis],
        fitness_fn: Callable[[Hypothesis], tuple[float, str]],
        top_n: int = 5,
    ) -> list[Hypothesis]:'''
NEW1 = '''    def select(
        self,
        population: list[Hypothesis],
        fitness_fn: Callable[[Hypothesis], tuple[float, str]],
        top_n: int = 5,
        threshold: float = 0.7,
    ) -> list[Hypothesis]:'''
if OLD1 in text:
    text = text.replace(OLD1, NEW1, 1)
    print("  FIX1: select(threshold=0.7)")
else:
    print("  WARN1: select signature не найдена")

# --- Фикс 2: select — порог ---
OLD2 = '            h.status = "verified" if h.fitness >= 0.7 else "failed"'
NEW2 = '            h.status = "verified" if h.fitness >= threshold else "failed"'
if OLD2 in text:
    text = text.replace(OLD2, NEW2, 1)
    print("  FIX2: h.fitness >= threshold")
else:
    print("  WARN2: h.status verified не найден")

# --- Фикс 3: evolve_branch — передать threshold ---
OLD3 = '        survivors = self.select(population, fitness_fn, top_n=top_n)'
NEW3 = '        threshold = 0.7 if category == "coding" else 0.5\n        survivors = self.select(population, fitness_fn, top_n=top_n, threshold=threshold)'
if OLD3 in text:
    text = text.replace(OLD3, NEW3, 1)
    print("  FIX3: survivors threshold")
else:
    print("  WARN3: survivors select не найден")

# --- Фикс 4: evolve_branch — final threshold ---
OLD4 = '        final = self.select(population, fitness_fn, top_n=top_n)'
NEW4 = '        final = self.select(population, fitness_fn, top_n=top_n, threshold=threshold)'
if OLD4 in text:
    text = text.replace(OLD4, NEW4, 1)
    print("  FIX4: final threshold")
else:
    print("  WARN4: final select не найден")

# --- Фикс 5: retry_failed — threshold ---
OLD5 = '''        retried = 0
        promoted = 0'''
NEW5 = '''        threshold = 0.7 if category == "coding" else 0.5
        retried = 0
        promoted = 0'''
if OLD5 in text:
    text = text.replace(OLD5, NEW5, 1)
    print("  FIX5: retry_failed threshold")
else:
    print("  WARN5: retry_failed не найден")

OLD6 = '            if f >= 0.5:'
NEW6 = '            if f >= threshold:'
if OLD6 in text:
    text = text.replace(OLD6, NEW6, 1)
    print("  FIX6: retry f >= threshold")
else:
    print("  WARN6: retry f >= 0.5 не найден")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: пороги по категориям (coding 0.7, finance 0.5)")