import _tee
import sys, json, inspect, importlib
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
print("=" * 70)
print("D6 EVOLUTION DIAG")
print("=" * 70)

# 1. Какой сейчас select() — по фитнесу или по рангу?
ev = importlib.import_module("scripts.evolution_engine")
sel_src = inspect.getsource(ev.EvolutionEngine.select)
print("\n--- select() source ---")
print(sel_src)
rank_based = "scored[top_n:]" in sel_src
print("RANK-BASED failed (старый баг) присутствует:", rank_based)

# 2. failed-гипотезы и их причины
tree_path = ROOT / "data" / "knowledge_tree" / "coding.json"
tree = json.loads(tree_path.read_text(encoding="utf-8"))
failed = tree.get("failed", [])
print("\nfailed count:", len(failed))
for fid in failed:
    n = tree["nodes"].get(fid, {})
    print("  %s fitness=%s" % (fid, n.get("fitness")))
    print("     reason=%s" % str(n.get("fossil_reason", ""))[:160])
    print("     text=%s" % str(n.get("text", ""))[:80])

# 3. Факториал — шаблон в CodeGenerator? (подмена генерации)
cg_src = (ROOT / "scripts" / "code_generator.py").read_text(encoding="utf-8", errors="replace")
print('\n"факториал" есть в шаблонах CodeGenerator:', '"факториал"' in cg_src)

# 4. Есть ли факториал/гласные в сильном оракуле?
stg_src = (ROOT / "scripts" / "strong_test_generator.py").read_text(encoding="utf-8", errors="replace")
print("factorial в StrongTestGenerator:", '"factorial"' in stg_src)
print("count_vowels в StrongTestGenerator:", '"count_vowels"' in stg_src)
print("\nD6 DONE")
