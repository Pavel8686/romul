"""
train_two_loras.py
V3.10.6 — Обучение двух LoRA: finance и python.
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from train_lora_v2 import train_lora_v2


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent

    print("=" * 60)
    print("Обучение двух LoRA")
    print("=" * 60)

    # 1. Финансы
    print("\n--- Финансы ---")
    with open(root / "data" / "lora_finance.json", "r", encoding="utf-8") as f:
        finance_data = json.load(f)

    finance_result = train_lora_v2(
        data=finance_data[:200],  # ограничиваем 200
        adapter_name="lora_finance",
        rank=16,
        epochs=5,
        lr=2e-4,
    )
    print(f"Finance: loss={finance_result['loss']}")

    # 2. Python
    print("\n--- Python ---")
    with open(root / "data" / "lora_python.json", "r", encoding="utf-8") as f:
        python_data = json.load(f)

    python_result = train_lora_v2(
        data=python_data[:200],  # ограничиваем 200
        adapter_name="lora_python",
        rank=16,
        epochs=5,
        lr=2e-4,
    )
    print(f"Python: loss={python_result['loss']}")

    print("\n" + "=" * 60)
    print("Итого:")
    print(f"  finance: {finance_result['loss']}")
    print(f"  python:  {python_result['loss']}")
    print("=" * 60)