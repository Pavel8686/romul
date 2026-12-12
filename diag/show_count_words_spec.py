import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.strong_test_generator import SPECS

spec = SPECS.get("count_words", {})
print("=== count_words spec ===")
print(spec.get("tests", "NOT FOUND"))
