# -*- coding: utf-8 -*-
import sys, json
from pathlib import Path
from collections import Counter

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT / "scripts"))

print("=" * 70)
print("ДИАГНОСТИКА ЭВОЛЮЦИИ (исправленная)")
print("=" * 70)

# Инициализация всех переменных ДО использования (фикс бага)
kinds_in_tree = 0
verified_in_tree = 0
tree_found = None

# ШАГ 1: трейсы
print("\n[1] ТРЕЙСЫ в replay_buffer")
rb = ROOT / "data" / "replay_buffer.jsonl"
traces = []
if rb.exists():
    for line in rb.open(encoding="utf-8"):
        if line.strip():
            try: traces.append(json.loads(line))
            except: pass
    cats = Counter(t.get("category","?") for t in traces)
    print(f"   всего: {len(traces)} | категории: {dict(cats)}")
    mk = [t for t in traces if t.get("category")=="market"]
    print(f"   market записей: {len(mk)}")
    if mk:
        kinds_top = Counter(str(t.get("kind")) for t in mk)
        print(f"   поле 'kind' в market: {dict(kinds_top.most_common(6))}")
else:
    print("   replay_buffer.jsonl НЕ найден")

# ШАГ 2: дерево знаний — ищем в нескольких местах
print("\n[2] ДЕРЕВО ЗНАНИЙ")
candidates = [
    ROOT / "data" / "knowledge_tree.json",
    ROOT / "data" / "knowledge_tree" / "market.json",
    ROOT / "data" / "knowledge_tree" / "finance.json",
]
for c in candidates:
    if c.exists():
        tree_found = c
        try:
            tree = json.loads(c.read_text(encoding="utf-8"))
            nodes = tree.get("nodes", {})
            if isinstance(nodes, dict):
                vals = list(nodes.values())
            else:
                vals = nodes
            kinds_in_tree = sum(1 for n in vals if isinstance(n,dict) and n.get("kind"))
            verified_in_tree = sum(1 for n in vals if isinstance(n,dict) and n.get("verified"))
            print(f"   найдено: {c}")
            print(f"   узлов: {len(vals)} | с 'kind': {kinds_in_tree} | с 'verified': {verified_in_tree}")
        except Exception as e:
            print(f"   найдено, но ошибка чтения: {e}")
        break
if tree_found is None:
    print("   дерево знаний не найдено ни в одном из путей")

# ШАГ 3: оракул
print("\n[3] ОРАКУЛ")
try:
    from market_oracle import MarketOracle
    oracle = MarketOracle()
    kinds_list = oracle.kinds()
    print(f"   всего видов: {len(kinds_list)}")
    calc_kinds = [k for k in kinds_list if k.startswith("calc_")]
    print(f"   числовых видов (calc_*): {len(calc_kinds)}")
    if calc_kinds:
        print(f"   список числовых: {calc_kinds}")
    else:
        print("   ⚠ числовых видов НЕТ — нужно добавить заново")
    # проверка, что все виды генерируются
    ok = 0
    for k in kinds_list:
        try:
            t = oracle.generate_task(k, seed=1)
            ok += 1
        except Exception:
            pass
    print(f"   генерируется видов: {ok}/{len(kinds_list)}")
except Exception as e:
    print(f"   ошибка импорта оракула: {e}")

print("\n" + "=" * 70)
print("ГОТОВО")
print("=" * 70)
