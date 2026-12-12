"""Тест LoRA на реальных данных."""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from train_lora_v2 import train_lora_v2

root = Path(__file__).resolve().parent.parent
data_path = root / "data" / "lora_data.json"

if not data_path.exists():
    print("Сначала запусти collect_lora_data.py")
    sys.exit(1)

with open(data_path, "r", encoding="utf-8") as f:
    data = json.load(f)

print(f"Загружено: {len(data)} текстов")

result = train_lora_v2(
    data=data,
    adapter_name="lora_finance_real",
    rank=16,
    epochs=10,
    lr=1e-3,
)
print(result)