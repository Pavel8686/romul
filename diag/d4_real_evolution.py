import _tee
import sys, json, time
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
print("=" * 70)
print("D4 REAL EVOLUTION CYCLE")
print("=" * 70)

# --- состояние ДО ---
from scripts.replay_buffer import ReplayBuffer
rb_before = ReplayBuffer()
stats_before = rb_before.stats()
print("\n[BEFORE] replay_buffer:", stats_before)

from scripts.evolution_engine import EvolutionEngine
e = EvolutionEngine()
tree_path = Path(r"G:\Romul\data\knowledge_tree\coding.json")
nodes_before = 0
verified_before = 0
if tree_path.exists():
    try:
        data = json.loads(tree_path.read_text(encoding="utf-8"))
        nodes_before = len(data.get("nodes", {}))
        verified_before = len(data.get("verified", []))
        print("[BEFORE] knowledge_tree/coding.json: nodes=%d, verified=%d" % (nodes_before, verified_before))
    except Exception as ex:
        print("[BEFORE] tree read error:", ex)

# --- сама эволюция ---
print("\n>>> evolve coding generations=2 population=3")
t0 = time.time()
result = e.evolve_branch(category="coding", generations=2, population_size=3, top_n=2)
print(">>> done in %.1f sec" % (time.time() - t0))
print()
print(json.dumps(result, ensure_ascii=False, indent=2))

# --- состояние ПОСЛЕ ---
print()
print("[AFTER] replay_buffer:", ReplayBuffer().stats())

if tree_path.exists():
    data = json.loads(tree_path.read_text(encoding="utf-8"))
    nodes_after = len(data.get("nodes", {}))
    verified_after = len(data.get("verified", []))
    print("[AFTER] knowledge_tree/coding.json: nodes=%d, verified=%d" % (nodes_after, verified_after))
    print("  Δ nodes:    %d" % (nodes_after - nodes_before))
    print("  Δ verified: %d" % (verified_after - verified_before))

    # Покажем содержимое verified
    print("\n[AFTER] verified IDs (last 5):")
    for vid in data.get("verified", [])[-5:]:
        node = data["nodes"].get(vid, {})
        txt = node.get("text", "")[:100]
        f = node.get("fitness", 0)
        ln = node.get("lineage", [])
        print("  %s  fitness=%.3f  lineage=%d  text=%s..." % (vid, f, len(ln), txt))

print("\nD4 DONE")
