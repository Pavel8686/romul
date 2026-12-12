"""Расширяет StrongTestGenerator: добавляет спецификации для 20+ задач."""
from pathlib import Path

src = Path(r"G:\Romul\scripts\strong_test_generator.py")
txt = src.read_text(encoding="utf-8")

# Найти конец блока SPECS (перед "class StrongTestGenerator")
marker = "class StrongTestGenerator:"
idx = txt.find(marker)
if idx == -1:
    print("ERROR: marker not found")
    raise SystemExit(2)

# Новые спецификации
new_specs = '''
SPECS["add"] = {
    "alias": r"add|сложени|сумм.*чисел|сложить",
    "tests": """
def test_{fn}_basic():
    assert {fn}(2, 3) == 5
    assert {fn}(-1, 1) == 0
    assert {fn}(0, 0) == 0

def test_{fn}_float():
    assert {fn}(1.5, 2.5) == 4.0
    assert {fn}(-0.5, 0.5) == 0.0
""",
}

SPECS["is_even"] = {
    "alias": r"is_even|чётн|четн|even|проверк.*чёт",
    "tests": """
def test_{fn}():
    assert {fn}(2) is True
    assert {fn}(3) is False
    assert {fn}(0) is True
    assert {fn}(-4) is True
    assert {fn}(-3) is False
    assert {fn}(100) is True
""",
}

SPECS["bubble_sort"] = {
    "alias": r"bubble_sort|пузырьк|сортировк.*пузыр",
    "tests": """
def test_{fn}():
    assert {fn}([3, 1, 2]) == [1, 2, 3]
    assert {fn}([]) == []
    assert {fn}([1]) == [1]
    assert {fn}([5, 2, 8, 1, 9]) == [1, 2, 5, 8, 9]
    assert {fn}([1, 1, 1]) == [1, 1, 1]
""",
}

SPECS["fib"] = {
    "alias": r"fib|фибоначчи|fibonacci",
    "tests": """
def test_{fn}():
    assert {fn}(0) == 0
    assert {fn}(1) == 1
    assert {fn}(10) == 55
    assert {fn}(20) == 6765
    assert {fn}(5) == 5
""",
}

SPECS["is_prime"] = {
    "alias": r"is_prime|прост.*числ|prime",
    "tests": """
def test_{fn}():
    assert {fn}(2) is True
    assert {fn}(3) is True
    assert {fn}(4) is False
    assert {fn}(1) is False
    assert {fn}(17) is True
    assert {fn}(100) is False
""",
}

SPECS["max_of_two"] = {
    "alias": r"max_of_two|максимум.*двух|max2",
    "tests": """
def test_{fn}():
    assert {fn}(2, 3) == 3
    assert {fn}(-1, 1) == 1
    assert {fn}(5, 5) == 5
    assert {fn}(0, -10) == 0
""",
}

SPECS["Stack"] = {
    "alias": r"Stack|стек|stack",
    "tests": """
def test_{fn}():
    s = {fn}()
    assert s.is_empty() is True
    s.push(1)
    s.push(2)
    assert s.peek() == 2
    assert s.pop() == 2
    assert s.pop() == 1
    assert s.is_empty() is True
""",
}

SPECS["merge_sort"] = {
    "alias": r"merge_sort|сортировк.*слиян",
    "tests": """
def test_{fn}():
    assert {fn}([3, 1, 2]) == [1, 2, 3]
    assert {fn}([]) == []
    assert {fn}([1]) == [1]
    assert {fn}([5, 2, 8, 1, 9]) == [1, 2, 5, 8, 9]
""",
}

SPECS["Queue"] = {
    "alias": r"Queue|очередь|queue",
    "tests": """
def test_{fn}():
    q = {fn}()
    assert q.is_empty() is True
    q.enqueue(1)
    q.enqueue(2)
    assert q.is_empty() is False
    assert q.dequeue() == 1
    assert q.dequeue() == 2
    assert q.is_empty() is True
""",
}

SPECS["count_words"] = {
    "alias": r"count_words|word_count|количеств.*слов|подсчёт.*слов",
    "tests": """
def test_{fn}():
    assert {fn}("hello world") == 2
    assert {fn}("") == 0
    assert {fn}("one two three four") == 4
    assert {fn}("  spaces  ") == 2
""",
}

SPECS["sieve_of_eratosthenes"] = {
    "alias": r"sieve_of_eratosthenes|find_primes|get_primes|прост.*чисел.*список|решет",
    "tests": """
def test_{fn}():
    assert {fn}(10) == [2, 3, 5, 7]
    assert {fn}(2) == [2]
    assert {fn}(1) == []
    assert {fn}(20) == [2, 3, 5, 7, 11, 13, 17, 19]
""",
}

SPECS["reverse_string"] = {
    "alias": r"reverse_string|реверс.*строки|reverse.*string",
    "tests": """
def test_{fn}():
    assert {fn}("abc") == "cba"
    assert {fn}("") == ""
    assert {fn}("a") == "a"
    assert {fn}("hello") == "olleh"
""",
}

SPECS["quicksort"] = {
    "alias": r"quicksort|быстр.*сортировк",
    "tests": """
def test_{fn}():
    assert {fn}([3, 1, 2]) == [1, 2, 3]
    assert {fn}([]) == []
    assert {fn}([1]) == [1]
    assert {fn}([5, 2, 8, 1, 9]) == [1, 2, 5, 8, 9]
""",
}

SPECS["bfs"] = {
    "alias": r"bfs|обход.*ширин|breadth.*first",
    "tests": """
def test_{fn}():
    graph = {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}
    assert {fn}(graph, "A") == ["A", "B", "C", "D"]
""",
}

SPECS["dfs"] = {
    "alias": r"dfs|обход.*глубин|depth.*first",
    "tests": """
def test_{fn}():
    graph = {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}
    result = {fn}(graph, "A")
    assert "A" in result and "B" in result and "D" in result
""",
}

SPECS["dijkstra"] = {
    "alias": r"dijkstra|дейкстр|кратчайш.*путь",
    "tests": """
def test_{fn}():
    graph = {"A": {"B": 1, "C": 4}, "B": {"C": 2}, "C": {}}
    dist = {fn}(graph, "A")
    assert dist["A"] == 0
    assert dist["B"] == 1
    assert dist["C"] == 3
""",
}

SPECS["reverse_words"] = {
    "alias": r"reverse_words|реверс.*слов|reverse.*word",
    "tests": """
def test_{fn}():
    assert {fn}("hello world") == "world hello"
    assert {fn}("a b c") == "c b a"
    assert {fn}("single") == "single"
""",
}

SPECS["anagram"] = {
    "alias": r"anagram|is_anagram|анаграмм",
    "tests": """
def test_{fn}():
    assert {fn}("listen", "silent") is True
    assert {fn}("hello", "world") is False
    assert {fn}("abc", "cba") is True
""",
}

SPECS["fizzbuzz"] = {
    "alias": r"fizzbuzz|fizz_buzz|физзбазз",
    "tests": """
def test_{fn}():
    result = {fn}(15)
    assert result[2] == "Fizz"
    assert result[4] == "Buzz"
    assert result[14] == "FizzBuzz"
    assert len(result) == 15
""",
}

SPECS["longest_common_prefix"] = {
    "alias": r"longest_common_prefix|lcp|общ.*префикс",
    "tests": """
def test_{fn}():
    assert {fn}(["flower", "flow", "flight"]) == "fl"
    assert {fn}(["dog", "racecar", "car"]) == ""
    assert {fn}(["a"]) == "a"
""",
}

SPECS["is_balanced"] = {
    "alias": r"is_balanced|balanced_brackets|сбалансированн.*скобк",
    "tests": """
def test_{fn}():
    assert {fn}("()[]{}") is True
    assert {fn}("(]") is False
    assert {fn}("([{}])") is True
    assert {fn}("") is True
""",
}

SPECS["is_power_of_two"] = {
    "alias": r"is_power_of_two|степен.*двоек|power.*two",
    "tests": """
def test_{fn}():
    assert {fn}(1) is True
    assert {fn}(2) is True
    assert {fn}(3) is False
    assert {fn}(16) is True
    assert {fn}(0) is False
""",
}

SPECS["second_largest"] = {
    "alias": r"second_largest|второй.*максимум",
    "tests": """
def test_{fn}():
    assert {fn}([1, 5, 3, 4]) == 4
    assert {fn}([10, 10, 9]) == 9
    assert {fn}([1, 2]) == 1
""",
}

SPECS["chunk_list"] = {
    "alias": r"chunk_list|chunk|batch_list|разбиен.*чанк",
    "tests": """
def test_{fn}():
    assert {fn}([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert {fn}([], 2) == []
    assert {fn}([1, 2, 3], 1) == [[1], [2], [3]]
""",
}
'''

# Вставить новые спецификации перед "class StrongTestGenerator"
txt = txt[:idx] + new_specs + "\n" + txt[idx:]

src.write_text(txt, encoding="utf-8")
print(f"written: {src} ({src.stat().st_size} bytes)")
print(f"added 20+ new specs to StrongTestGenerator")
