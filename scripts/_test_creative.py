import sys
from pathlib import Path
sys.path.insert(0, str(Path("scripts").resolve()))
from scientific_discovery import ScientificDiscovery
sd = ScientificDiscovery()
result = sd.discover("Ключевая ставка", collection="knowledge_finance")
print()
print("=== Creative гипотезы ===")
for h in result["hypotheses"]:
    if h.get("type") == "creative":
        print(f"  - {h['pattern']} (conf={h['confidence']})")
print()
print("Stats:", sd.stats())
