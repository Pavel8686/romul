# G:\Romul\scripts\_patch_testgen_v2.py
"""Вставить 5 шаблонов (quicksort, bfs, dfs, dijkstra, kmp_search) в TEMPLATES."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "test_generator.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4202c"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Проверка: если 'quicksort' в TEMPLATES (по regex), SKIP
if 'quicksort\\w*' in text or 'quicksort\\\\w*' in text:
    print("SKIP: quicksort в TEMPLATES")
    sys.exit(0)

# Найти КОНЕЦ TEMPLATES — последняя "]" на уровне 0
# Найти "]\n\n\nclass TestGenerator" или "]\n\nclass TestGenerator" или "]\nclass TestGenerator"
import re
m = re.search(r"(TEMPLATES\s*=\s*\[.*?\n\])(\s*\n\s*\n?class TestGenerator)", text, re.DOTALL)
if not m:
    print("ERROR: не найден конец TEMPLATES перед class TestGenerator")
    print("Пришли Get-Content test_generator.py | Select-Object -Skip 150 -First 20")
    sys.exit(1)

end_idx = m.end(1)  # позиция "]"
print(f"  Конец TEMPLATES: индекс {end_idx}")

NEW_BLOCK = '''
    # V4.20.2: +5 шаблонов (quicksort, bfs, dfs, dijkstra, kmp_search)
    (r"def (?P<fn>quicksort\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}([3, 1, 2]) == [1, 2, 3]
    assert {fn}([]) == []
    assert {fn}([1]) == [1]
"""),
    (r"def (?P<fn>bfs\\w*)\\([^)]+\\)", """
def test_{fn}():
    graph = {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}
    assert {fn}(graph, "A") == ["A", "B", "C", "D"]
"""),
    (r"def (?P<fn>dfs\\w*)\\([^)]+\\)", """
def test_{fn}():
    graph = {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}
    result = {fn}(graph, "A")
    assert "A" in result and "B" in result and "D" in result
"""),
    (r"def (?P<fn>dijkstra\\w*)\\([^)]+\\)", """
def test_{fn}():
    graph = {"A": {"B": 1, "C": 4}, "B": {"C": 2}, "C": {}}
    dist = {fn}(graph, "A")
    assert dist["A"] == 0
    assert dist["B"] == 1
    assert dist["C"] == 3
"""),
    (r"def (?P<fn>kmp_search\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("hello world", "world") == 6
    assert {fn}("hello", "xyz") == -1
"""),
'''

# Вставить NEW_BLOCK перед "]" (end_idx - 1)
new_text = text[:end_idx - 1] + NEW_BLOCK + text[end_idx - 1:]

with open(path, "w", encoding="utf-8") as f:
    f.write(new_text)
print("OK: +5 шаблонов вставлены перед закрывающей ]")