import _tee
import sys
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.strong_test_generator import StrongTestGenerator, SPECS

stg = StrongTestGenerator()
print(f"Total specs in StrongTestGenerator: {len(SPECS)}")
print(f"Specs: {list(SPECS.keys())}")

# Тест: генерация для разных задач
tasks = [
    ("напиши функцию сложения двух чисел", "def add(a, b): return a + b"),
    ("напиши функцию проверки чётности", "def is_even(n): return n % 2 == 0"),
    ("напиши функцию сортировки пузырьком", "def bubble_sort(arr): ..."),
    ("напиши функцию Фибоначчи", "def fib(n): ..."),
    ("напиши функцию проверки простого числа", "def is_prime(n): ..."),
    ("напиши класс Stack", "class Stack: ..."),
    ("напиши функцию сортировки слиянием", "def merge_sort(arr): ..."),
    ("напиши класс Queue", "class Queue: ..."),
    ("напиши функцию подсчёта слов", "def count_words(s): ..."),
    ("напиши функцию решета Эратосфена", "def sieve_of_eratosthenes(n): ..."),
    ("напиши функцию быстрой сортировки", "def quicksort(arr): ..."),
    ("напиши функцию BFS", "def bfs(graph, start): ..."),
    ("напиши функцию DFS", "def dfs(graph, start): ..."),
    ("напиши функцию Дейкстры", "def dijkstra(graph, start): ..."),
    ("напиши функцию FizzBuzz", "def fizzbuzz(n): ..."),
]

print("\n=== Testing StrongTestGenerator ===")
for desc, code in tasks:
    tests = stg.generate(code, desc)
    n_tests = tests.count("def test_") if tests else 0
    status = "OK" if n_tests > 0 else "NO SPEC"
    print(f"  {desc:40s} -> {status} ({n_tests} tests)")
