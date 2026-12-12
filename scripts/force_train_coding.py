"""V4.10p: принудительный LoRA train coding (в обход chat.py)."""
import sys
sys.path.insert(0, "scripts")
from adapter_trainer import AdapterTrainer
from pathlib import Path

ROOT = Path(".").resolve()
at = AdapterTrainer(ROOT)
print(f"AdapterTrainer loaded, chunks: {at.vstore.count('knowledge_coding') if hasattr(at, 'vstore') else '?'}")
print(f"stats: {at.stats()}")

try:
    result = at.train("coding")
    print(f"train('coding') result: {result}")
except Exception as e:
    import traceback
    print(f"FAIL: {type(e).__name__}: {e}")
    print(traceback.format_exc())