import sys, json, shutil
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "market_oracle.py"
BK = ROOT / "_backup_patch" / ("market_oracle_debug_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
shutil.copy2(F, BK)
print("backup:", BK.name)

s = F.read_text(encoding="utf-8-sig")

# ---------- 1. Добавляем пример в template ----------
# Ищем все template и добавляем пример кода
EXAMPLE = "\n\nПример ответа: def solve():\n    # ваш расчёт\n    return 123.45"

templates = [
    ("calc_bond_dirty_price", "Напиши функцию solve() без аргументов"),
    ("calc_bond_coupon_tax", "Напиши функцию solve() без аргументов"),
    ("calc_bond_net_profit", "Напиши функцию solve() без аргументов"),
    ("calc_bond_price_for_yield", "Напиши функцию solve() без аргументов"),
    ("calc_breakeven_default", "Напиши функцию solve() без аргументов"),
]

for kind, marker in templates:
    # Ищем template в SPECS
    pat = f'"{kind}":'
    if pat not in s:
        print(f"SKIP: {kind} not found")
        continue
    
    # Ищем "template": "..."
    idx = s.find(pat)
    tpl_start = s.find('"template":', idx)
    if tpl_start == -1 or tpl_start > idx + 500:
        print(f"SKIP: {kind} template not found")
        continue
    
    # Ищем закрывающую кавычку template
    quote1 = s.find('"', tpl_start + len('"template":'))
    quote2 = s.find('"', quote1 + 1)
    quote3 = s.find('"', quote2 + 1)
    
    # Вставляем пример перед закрывающей кавычкой
    if quote3 != -1:
        s = s[:quote3] + EXAMPLE + s[quote3:]
        print(f"OK: {kind} template extended")

F.write_text(s, encoding="utf-8")

# ---------- 2. Компилируем ----------
try:
    import py_compile
    py_compile.compile(str(F), doraise=True)
    print("compile OK")
except Exception as e:
    print("COMPILE FAIL:", e)
    shutil.copy2(BK, F)
    sys.exit(1)

# ---------- 3. Запускаем эволюцию БЕЗ ОТКАТА ----------
sys.path.insert(0, str(ROOT))
import importlib
import scripts.market_oracle as mo
importlib.reload(mo)
import scripts.evolution_engine as ee
importlib.reload(ee)

oracle = mo.MarketOracle()
eng = ee.EvolutionEngine()

# Проверяем, что все 5 числовых видов на месте
numeric_kinds = [k for k in oracle.SPECS if k.startswith("calc_")]
print(f"\nчисловые виды: {numeric_kinds}")
if len(numeric_kinds) != 5:
    print("FAIL: expected 5 numeric kinds")
    sys.exit(1)

# Смещение на первый числовой вид
rot = ROOT / "data" / "market_kind_rotation.json"
idx = list(oracle.SPECS.keys()).index(numeric_kinds[0])
rot.write_text(json.dumps({"offset": idx, "seq": 999999, "last_kinds": []}, ensure_ascii=False), encoding="utf-8")

# Запускаем 1 поколение с 5 особями
print("\n=== evolve_branch: market, gen=1, pop=5 ===")
res = eng.evolve_branch(category="market", generations=1, population_size=5, top_n=2)
print("result:", json.dumps(res, ensure_ascii=False))

# ---------- 4. Читаем дерево знаний ----------
tree = ROOT / "data" / "knowledge_tree" / "market.json"
if tree.exists():
    d = json.loads(tree.read_text(encoding="utf-8"))
    nodes = d.get("nodes", d if isinstance(d, list) else [])
    if isinstance(nodes, dict):
        nodes = list(nodes.values())
    
    # Сортируем по ts, берём последние 5
    recent = sorted(nodes, key=lambda n: n.get("ts", 0), reverse=True)[:5]
    
    print("\n=== СВЕЖИЕ УЗЛЫ ДЕРЕВА (последние 5) ===")
    for i, n in enumerate(recent, 1):
        print(f"\n--- узел {i} ---")
        print("kind:", n.get("kind"))
        print("verified:", n.get("verified"))
        print("fitness:", n.get("fitness"))
        
        # Промпт (обрезан)
        prompt = n.get("prompt", "")
        print("prompt[:200]:", prompt[:200].replace("\n", " "))
        
        # Код модели
        code = n.get("code", "")
        print("CODE:")
        print(code[:600] if code else "(пусто)")
        
        # Причина отказа
        reason = n.get("reason", "")
        if reason:
            print("REASON:", reason[:400])
        
        print("-" * 60)

# ---------- 5. НЕ ОТКАТЫВАЕМ ----------
print("\nФайл НЕ откачен, оставлен для анализа")
print("Backup:", BK.name)

# Проверка результата
verified = res.get("verified", 0)
failed = res.get("failed", 0)
print(f"\nИТОГ: verified={verified}, failed={failed}")
if verified == 0:
    print("Все особи упали — нужна точечная правка промптов")
    print("Пришлите вывод выше, я увижу код модели и исправлю промпт")
else:
    print(f"Успех: {verified} из 5 особей прошли верификацию")
