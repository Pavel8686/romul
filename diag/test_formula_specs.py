import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.macro_oracle import SPECS

formula_kinds = [k for k in SPECS if k.startswith("formula_")]
print("Formula specs:", formula_kinds)
for k in formula_kinds:
    spec = SPECS[k]
    print(f"\n=== {k} ===")
    print(f"question: {spec['question'][:100]}...")
    print(f"test_code: {spec['test_code'][:100]}...")
    print(f"check function: {type(spec.get('check'))}")
