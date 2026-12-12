import json
from pathlib import Path

# Читаем трейсы
with open(r"G:\Romul\data\lora_dataset\train.jsonl", encoding="utf-8") as f:
    data = [json.loads(line) for line in f]

# Фильтруем market
market = [d for d in data if d.get("category") == "market"]
print(f"Market примеров: {len(market)}")

# Смотрим на виды математики
from collections import Counter
kinds = Counter()
for m in market:
    prompt = m["prompt"]
    if "bond_dirty_price" in prompt:
        kinds["dirty_price"] += 1
    elif "calc_bond_net_profit" in prompt:
        kinds["net_profit"] += 1
    elif "breakeven_default_prob" in prompt:
        kinds["breakeven"] += 1
    elif "bond_price_for_yield" in prompt:
        kinds["price_for_yield"] += 1
    elif "bond_coupon_tax" in prompt:
        kinds["coupon_tax"] += 1
    elif "bond_xirr" in prompt:
        kinds["xirr"] += 1
    else:
        kinds["other"] += 1

print("Покрытие математики:")
for k, v in sorted(kinds.items(), key=lambda x: -x[1]):
    print(f"  {k}: {v}")

# Проверяем качество промптов
print("\nПримеры промптов:")
for i, m in enumerate(market[:3], 1):
    print(f"\n{i}. {m['prompt'][:200]}...")
    print(f"   Ответ: {m['answer'][:100]}...")