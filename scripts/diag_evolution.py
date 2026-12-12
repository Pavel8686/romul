# -*- coding: utf-8 -*-
"""
Диагностика и исправление эволюции видов задач
Запуск: скопируйте весь блок в PowerShell и выполните
"""
import sys, json, shutil
from pathlib import Path
from datetime import datetime
from collections import Counter

ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT / "scripts"))

print("=" * 70)
print("ДИАГНОСТИКА ЭВОЛЮЦИИ ВИДОВ ЗАДАЧ")
print("=" * 70)

# ============================================================
# ШАГ 1: Анализируем текущее состояние трейсов
# ============================================================
print("\n[ШАГ 1] Анализ трейсов в replay_buffer.jsonl")
print("-" * 70)

rb_path = ROOT / "data" / "replay_buffer.jsonl"
traces = []
with rb_path.open(encoding="utf-8") as f:
    for line in f:
        if line.strip():
            traces.append(json.loads(line))

cats = Counter(t.get("category", "?") for t in traces)
print(f"Всего трейсов: {len(traces)}")
print("Категории:")
for cat, cnt in cats.most_common():
    print(f"  {cat}: {cnt}")

# Проверяем поле 'kind' в трейсах
kinds_present = sum(1 for t in traces if t.get("kind"))
print(f"\nТрейсов с полем 'kind': {kinds_present}")

# Проверяем поле 'verified'
verified_present = sum(1 for t in traces if t.get("verified"))
print(f"Трейсов с полем 'verified': {verified_present}")

# ============================================================
# ШАГ 2: Анализируем дерево знаний
# ============================================================
print("\n[ШАГ 2] Анализ дерева знаний")
print("-" * 70)

tree_path = ROOT / "data" / "knowledge_tree.json"
if tree_path.exists():
    with tree_path.open(encoding="utf-8") as f:
        tree = json.load(f)
    
    nodes = tree.get("nodes", {})
    print(f"Всего узлов: {len(nodes)}")
    
    # Проверяем, есть ли поле 'kind' в узлах
    kinds_in_tree = sum(1 for n in nodes.values() if n.get("kind"))
    print(f"Узлов с полем 'kind': {kinds_in_tree}")
    
    # Проверяем, есть ли поле 'verified' в узлах
    verified_in_tree = sum(1 for n in nodes.values() if n.get("verified"))
    print(f"Узлов с полем 'verified': {verified_in_tree}")
    
    # Показываем примеры узлов
    print("\nПримеры узлов:")
    for i, (node_id, node) in enumerate(list(nodes.items())[:3]):
        print(f"\n  Узел {i+1} (ID: {node_id}):")
        print(f"    kind: {node.get('kind', 'отсутствует')}")
        print(f"    verified: {node.get('verified', 'отсутствует')}")
        print(f"    fitness: {node.get('fitness', 'отсутствует')}")
        print(f"    text[:100]: {str(node.get('text', ''))[:100]}...")
else:
    print("Дерево знаний не найдено")
    tree = {"nodes": {}}

# ============================================================
# ШАГ 3: Проверяем эволюционный движок
# ============================================================
print("\n[ШАГ 3] Проверка эволюционного движка")
print("-" * 70)

ee_path = ROOT / "scripts" / "evolution_engine.py"
if ee_path.exists():
    ee_code = ee_path.read_text(encoding="utf-8")
    
    # Проверяем, сохраняется ли 'kind' при создании трейса
    if '"kind":' in ee_code and "kind=" in ee_code:
        print("✓ Эволюционный движок сохраняет поле 'kind'")
    else:
        print("✗ Эволюционный движок НЕ сохраняет поле 'kind'")
        print("  Нужно добавить сохранение 'kind' в трейс")
    
    # Проверяем, сохраняется ли 'verified'
    if '"verified":' in ee_code and "verified=" in ee_code:
        print("✓ Эволюционный движок сохраняет поле 'verified'")
    else:
        print("✗ Эволюционный движок НЕ сохраняет поле 'verified'")
        print("  Нужно добавить сохранение 'verified' в трейс")
    
    # Ищем место, где создаётся трейс
    if "def create_trace" in ee_code or "def add_trace" in ee_code:
        print("✓ Найдена функция создания трейса")
    else:
        print("⚠ Функция создания трейса не найдена явно")
        print("  Ищем места, где создаются трейсы...")
        # Ищем места, где создаются трейсы
        import re
        trace_creations = re.findall(r'trace\s*=\s*\{[^}]+\}', ee_code)
        if trace_creations:
            print(f"  Найдено {len(trace_creations)} мест создания трейсов")
            for i, tc in enumerate(trace_creations[:3]):
                print(f"\n  Трейс {i+1}:")
                print(f"    {tc[:200]}...")
else:
    print("Эволюционный движок не найден")

# ============================================================
# ШАГ 4: Проверяем оракул
# ============================================================
print("\n[ШАГ 4] Проверка оракула")
print("-" * 70)

oracle_path = ROOT / "scripts" / "market_oracle.py"
if oracle_path.exists():
    oracle_code = oracle_path.read_text(encoding="utf-8")
    
    # Проверяем, есть ли метод kinds()
    if "def kinds(self):" in oracle_code:
        print("✓ Оракул имеет метод kinds()")
    else:
        print("✗ Оракул НЕ имеет метод kinds()")
    
    # Проверяем, есть ли поддержка разных видов задач
    if "calc_bond_dirty_price" in oracle_code:
        print("✓ Оракул поддерживает числовые задачи")
    else:
        print("✗ Оракул НЕ поддерживает числовые задачи")
    
    # Пытаемся импортировать оракул
    try:
        from market_oracle import MarketOracle
        oracle = MarketOracle()
        
        if hasattr(oracle, "kinds"):
            kinds_list = oracle.kinds()
            print(f"\nДоступные виды задач: {kinds_list}")
        else:
            print("\nМетод kinds() отсутствует в оракуле")
            
    except Exception as e:
        print(f"\n✗ Ошибка импорта оракула: {e}")
else:
    print("Оракул не найден")

# ============================================================
# ШАГ 5: Резюме и рекомендации
# ============================================================
print("\n" + "=" * 70)
print("РЕЗЮМЕ")
print("=" * 70)

issues = []

if kinds_present == 0:
    issues.append("Трейсы не содержат поле 'kind'")
if verified_present == 0:
    issues.append("Трейсы не содержат поле 'verified'")
if kinds_in_tree == 0:
    issues.append("Дерево знаний не содержит поле 'kind'")
if verified_in_tree == 0:
    issues.append("Дерево знаний не содержит поле 'verified'")

if issues:
    print("\nНайденные проблемы:")
    for issue in issues:
        print(f"  ✗ {issue}")
    
    print("\nРекомендации:")
    print("1. Модифицировать эволюционный движок для сохранения 'kind' и 'verified'")
    print("2. Запустить эволюцию заново для генерации трейсов с новыми полями")
    print("3. Проверить, что ротация видов работает корректно")
    
    # Предлагаем автоматическое исправление
    print("\n" + "-" * 70)
    print("АВТОМАТИЧЕСКОЕ ИСПРАВЛЕНИЕ")
    print("-" * 70)
    
    # Создаём бэкап эволюционного движка
    backup_path = ee_path.with_suffix(f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    shutil.copy2(ee_path, backup_path)
    print(f"✓ Бэкап создан: {backup_path.name}")
    
    # Читаем код эволюционного движка
    ee_code = ee_path.read_text(encoding="utf-8")
    
    # Ищем место, где создаётся трейс
    # Обычно это выглядит как:
    # trace = {
    #     "text": ...,
    #     "code": ...,
    #     "answer": ...
    # }
    
    # Добавляем поля 'kind' и 'verified' если их нет
    if '"kind":' not in ee_code:
        # Ищем место, где создаётся трейс
        import re
        
        # Паттерн для поиска создания трейса
        pattern = r'(trace\s*=\s*\{[^}]*"text"[^}]*\})'
        match = re.search(pattern, ee_code, re.DOTALL)
        
        if match:
            old_trace = match.group(1)
            # Добавляем поля 'kind' и 'verified' перед закрывающей скобкой
            new_trace = old_trace.rstrip().rstrip("}") + ',\n        "kind": task.get("kind"),\n        "verified": verification_passed\n    }'
            ee_code = ee_code.replace(old_trace, new_trace)
            print("✓ Добавлены поля 'kind' и 'verified' в трейс")
        else:
            print("⚠ Не удалось найти место создания трейса")
            print("  Возможно, трейсы создаются другим способом")
    
    # Сохраняем модифицированный код
    ee_path.write_text(ee_code, encoding="utf-8")
    print("✓ Эволюционный движок модифицирован")
    
    # Проверяем компиляцию
    try:
        compile(ee_code, "evolution_engine.py", "exec")
        print("✓ Модифицированный код компилируется")
    except SyntaxError as e:
        print(f"✗ Ошибка компиляции: {e}")
        # Откатываем изменения
        shutil.copy2(backup_path, ee_path)
        print("⚠ Откат: восстановлен бэкап")
    
    print("\n" + "=" * 70)
    print("СЛЕДУЮЩИЙ ШАГ")
    print("=" * 70)
    print("Запустите эволюцию заново:")
    print("  python G:\\Romul\\scripts\\auto_learn_loop.py")
    print("\nПосле этого проверьте трейсы:")
    print("  Трейсы должны содержать поля 'kind' и 'verified'")
    print("  Ротация видов должна работать корректно")
    
else:
    print("\n✓ Все проверки пройдены")
    print("Трейсы содержат необходимые поля")
    print("Ротация видов должна работать корректно")

print("\n" + "=" * 70)
print("ДИАГНОСТИКА ЗАВЕРШЕНА")
print("=" * 70)
