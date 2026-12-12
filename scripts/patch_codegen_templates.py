"""V4.1b: CodeGenerator — 6 новых шаблонов (medium/hard).
Идемпотентно. Бэкап: scripts/code_generator.py.bak.v41b
"""
import shutil
from pathlib import Path

CG = Path("scripts/code_generator.py")
BAK = Path("scripts/code_generator.py.bak.v41b")

# ANCHOR: закрывающая `}` после TEMPLATES (строка 103)
OLD = '''    "paginate_feed": 'def paginate_feed(items, per_page):\\n    """Генератор страниц."""\\n    if per_page <= 0:\\n        raise ValueError("per_page > 0")\\n    for i in range(0, len(items), per_page):\\n        yield items[i:i + per_page]\\n',
}'''

NEW = '''    "paginate_feed": 'def paginate_feed(items, per_page):\\n    """Генератор страниц."""\\n    if per_page <= 0:\\n        raise ValueError("per_page > 0")\\n    for i in range(0, len(items), per_page):\\n        yield items[i:i + per_page]\\n',
    # V4.1b: medium/hard алгоритмы
    "бинарный поиск": 'def binary_search(arr, target):\\n    """Бинарный поиск в отсортированном массиве."""\\n    lo, hi = 0, len(arr) - 1\\n    while lo <= hi:\\n        mid = (lo + hi) // 2\\n        if arr[mid] == target:\\n            return mid\\n        elif arr[mid] < target:\\n            lo = mid + 1\\n        else:\\n            hi = mid - 1\\n    return -1\\n',
    "binary_search": 'def binary_search(arr, target):\\n    """Бинарный поиск."""\\n    lo, hi = 0, len(arr) - 1\\n    while lo <= hi:\\n        mid = (lo + hi) // 2\\n        if arr[mid] == target:\\n            return mid\\n        elif arr[mid] < target:\\n            lo = mid + 1\\n        else:\\n            hi = mid - 1\\n    return -1\\n',
    "палиндром": 'def is_palindrome(s):\\n    """Проверка палиндрома."""\\n    s = s.lower().replace(" ", "")\\n    return s == s[::-1]\\n',
    "palindrome": 'def is_palindrome(s):\\n    """Проверка палиндрома."""\\n    s = s.lower().replace(" ", "")\\n    return s == s[::-1]\\n',
    "пузырьком": 'def bubble_sort(arr):\\n    """Сортировка пузырьком."""\\n    n = len(arr)\\n    for i in range(n):\\n        for j in range(0, n - i - 1):\\n            if arr[j] > arr[j + 1]:\\n                arr[j], arr[j + 1] = arr[j + 1], arr[j]\\n    return arr\\n',
    "bubble_sort": 'def bubble_sort(arr):\\n    """Сортировка пузырьком."""\\n    n = len(arr)\\n    for i in range(n):\\n        for j in range(0, n - i - 1):\\n            if arr[j] > arr[j + 1]:\\n                arr[j], arr[j + 1] = arr[j + 1], arr[j]\\n    return arr\\n',
    "стек": 'class Stack:\\n    """Стек (LIFO)."""\\n\\n    def __init__(self):\\n        self._items = []\\n\\n    def push(self, item):\\n        self._items.append(item)\\n\\n    def pop(self):\\n        if not self._items:\\n            raise IndexError("pop from empty stack")\\n        return self._items.pop()\\n\\n    def peek(self):\\n        if not self._items:\\n            raise IndexError("peek from empty stack")\\n        return self._items[-1]\\n\\n    def is_empty(self):\\n        return len(self._items) == 0\\n',
    "stack": 'class Stack:\\n    """Стек (LIFO)."""\\n\\n    def __init__(self):\\n        self._items = []\\n\\n    def push(self, item):\\n        self._items.append(item)\\n\\n    def pop(self):\\n        if not self._items:\\n            raise IndexError("pop from empty stack")\\n        return self._items.pop()\\n\\n    def peek(self):\\n        if not self._items:\\n            raise IndexError("peek from empty stack")\\n        return self._items[-1]\\n\\n    def is_empty(self):\\n        return len(self._items) == 0\\n',
    "мемоизац": 'def memoize(func):\\n    """Декоратор мемоизации (кеш)."""\\n    cache = {}\\n\\n    def wrapper(*args):\\n        if args not in cache:\\n            cache[args] = func(*args)\\n        return cache[args]\\n\\n    return wrapper\\n',
    "memoize": 'def memoize(func):\\n    """Декоратор мемоизации (кеш)."""\\n    cache = {}\\n\\n    def wrapper(*args):\\n        if args not in cache:\\n            cache[args] = func(*args)\\n        return cache[args]\\n\\n    return wrapper\\n',
    "in-order": 'def inorder(node):\\n    """Обход бинарного дерева in-order."""\\n    if node is None:\\n        return []\\n    return inorder(node.left) + [node.value] + inorder(node.right)\\n',
    "inorder": 'def inorder(node):\\n    """Обход бинарного дерева in-order."""\\n    if node is None:\\n        return []\\n    return inorder(node.left) + [node.value] + inorder(node.right)\\n',
}'''

def main():
    if not CG.exists():
        print(f"FAIL: {CG} не найден")
        return 1
    src = CG.read_text(encoding="utf-8")
    if "V4.1b: medium/hard" in src:
        print("OK: V4.1b уже применён")
        return 0
    if OLD not in src:
        print("FAIL: не нашёл закрывающую `}` после TEMPLATES")
        print("Пришли: Get-Content .\\scripts\\code_generator.py | Select-Object -Skip 95 -First 10")
        return 2
    if not BAK.exists():
        shutil.copy2(CG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(OLD, NEW, 1)
    CG.write_text(src, encoding="utf-8")
    print(f"OK: {CG} обновлён (+6 шаблонов, 12 keywords)")
    print("Проверка: python .\\scripts\\test_coding_v2.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())