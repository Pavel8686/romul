import _tee
import sys, json
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
print("=" * 70)
print("D7 EVOLUTION DIAGNOSTICS")
print("=" * 70)

from scripts.evolution_engine import EvolutionEngine
from scripts.test_generator import TestGenerator
from scripts.strong_test_generator import StrongTestGenerator

e = EvolutionEngine()
tg = TestGenerator()
stg = StrongTestGenerator()

tree_path = ROOT / "data" / "knowledge_tree" / "coding.json"
tree = json.loads(tree_path.read_text(encoding="utf-8"))

# Найти последние 4 гипотезы (новые, которые failed)
all_nodes = tree.get("nodes", {})
failed_ids = tree.get("failed", [])[-4:]  # последние 4 failed

print(f"\n=== Last 4 failed hypotheses ===")
for fid in failed_ids:
    node = all_nodes.get(fid, {})
    text = node.get("text", "")
    fitness = node.get("fitness", 0)
    reason = node.get("fossil_reason", "")
    
    print(f"\n--- {fid} ---")
    print(f"text: {text[:100]}")
    print(f"fitness: {fitness}")
    print(f"reason: {reason[:200]}")
    
    # Попытаться воспроизвести генерацию
    from scripts.evolution_engine import Hypothesis
    h = Hypothesis.from_dict(node)
    
    try:
        code = e._extract_code(h)
        print(f"\n_extract_code -> {len(code)} chars")
        print(f"code preview: {code[:200]}")
        
        # TestGenerator
        tests_weak = tg.generate(code, description=h.text)
        print(f"\nTestGenerator -> {len(tests_weak)} chars, {tests_weak.count('def test_')} tests")
        if tests_weak:
            print(f"tests preview: {tests_weak[:200]}")
        
        # StrongTestGenerator
        tests_strong = stg.generate(code, description=h.text)
        print(f"\nStrongTestGenerator -> {len(tests_strong)} chars, {tests_strong.count('def test_')} tests")
        if tests_strong:
            print(f"tests preview: {tests_strong[:200]}")
        
        # Если нет тестов — почему?
        if not tests_weak and not tests_strong:
            print("\n!!! NO TESTS GENERATED !!!")
            print("TestGenerator: шаблон не найден по code и description")
            print("StrongTestGenerator: задача не в списке известных")
        
    except Exception as ex:
        print(f"\nERROR: {type(ex).__name__}: {ex}")

print("\nD7 DONE")
