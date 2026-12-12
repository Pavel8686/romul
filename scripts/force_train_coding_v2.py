"""V4.11: принудительный LoRA train coding — переиспользует существующий VectorStore."""
import sys
sys.path.insert(0, "scripts")
from pathlib import Path

ROOT = Path(".").resolve()

# 1. Создаём VectorStore ОДИН раз
from vector_store import VectorStore
vstore = VectorStore(ROOT)
print(f"VectorStore OK, coding count: {vstore.count('knowledge_coding')}", flush=True)

# 2. AdapterTrainer с готовым vstore (если поддерживает)
from adapter_trainer import AdapterTrainer
try:
    at = AdapterTrainer(ROOT, vstore=vstore)
    print("AdapterTrainer OK (with vstore)", flush=True)
except TypeError:
    # fallback: AdapterTrainer без vstore
    at = AdapterTrainer(ROOT)
    at.vstore = vstore
    print("AdapterTrainer OK (vstore injected)", flush=True)

print(f"stats: {at.stats()}", flush=True)

# 3. Train
try:
    result = at.train("coding")
    print(f"train('coding') result: {result}", flush=True)
except Exception as e:
    import traceback
    print(f"FAIL: {type(e).__name__}: {e}", flush=True)
    print(traceback.format_exc(), flush=True)