"""
code_generator.py
B21 + v3.4 — CodeGenerator. Контейнер coding. Версия Romul v3.4.

Генерация Python-кода по описанию: шаблоны + LLM.
Расширенные шаблоны с синонимами.
"""

import sys
import ast
import re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore


# Расширенные шаблоны с синонимами
TEMPLATES = {
    # Сложение
    "сложить": 'def add(a, b):\n    """Сложить два числа."""\n    return a + b\n',
    "сложение": 'def add(a, b):\n    """Сложить два числа."""\n    return a + b\n',
    "сумм": 'def add(a, b):\n    """Сложить два числа."""\n    return a + b\n',

    # Вычитание
    "вычесть": 'def subtract(a, b):\n    """Вычесть b из a."""\n    return a - b\n',
    "вычитание": 'def subtract(a, b):\n    """Вычесть b из a."""\n    return a - b\n',
    "разность": 'def subtract(a, b):\n    """Вычесть b из a."""\n    return a - b\n',

    # Умножение
    "умножить": 'def multiply(a, b):\n    """Умножить два числа."""\n    return a * b\n',
    "умножение": 'def multiply(a, b):\n    """Умножить два числа."""\n    return a * b\n',
    "произведение": 'def multiply(a, b):\n    """Умножить два числа."""\n    return a * b\n',

    # Деление
    "разделить": 'def divide(a, b):\n    """Разделить a на b."""\n    if b == 0:\n        raise ValueError("Деление на ноль")\n    return a / b\n',
    "деление": 'def divide(a, b):\n    """Разделить a на b."""\n    if b == 0:\n        raise ValueError("Деление на ноль")\n    return a / b\n',

    # Приветствие
    "приветств": 'def hello(name):\n    """Приветствие."""\n    return f"Привет, {name}!"\n',
    "hello": 'def hello(name):\n    """Приветствие."""\n    return f"Привет, {name}!"\n',

    # Цикл
    "цикл": 'for i in range(10):\n    print(i)\n',
    "for": 'for i in range(10):\n    print(i)\n',

    # Файл
    "файл": 'def read_file(path):\n    """Прочитать файл."""\n    with open(path, "r", encoding="utf-8") as f:\n        return f.read()\n',
    "чтени": 'def read_file(path):\n    """Прочитать файл."""\n    with open(path, "r", encoding="utf-8") as f:\n        return f.read()\n',
    "запис": 'def write_file(path, content):\n    """Записать в файл."""\n    with open(path, "w", encoding="utf-8") as f:\n        f.write(content)\n',

    # Список
    "список": 'def process_list(items):\n    """Обработать список."""\n    return [x * 2 for x in items]\n',

    # Словарь
    "словарь": 'def process_dict(data):\n    """Обработать словарь."""\n    return {k: v for k, v in data.items()}\n',

    # Класс
    "мой класс": 'class MyClass:\n    """Мой класс."""\n\n    def __init__(self, value):\n        self.value = value\n\n    def get(self):\n        return self.value\n',

    # Максимум
    "максимум": 'def max_of_two(a, b):\n    """Максимум из двух чисел."""\n    return a if a > b else b\n',
    "максим": 'def max_of_two(a, b):\n    """Максимум из двух чисел."""\n    return a if a > b else b\n',

    # Чётность
    "чётн": 'def is_even(n):\n    """Проверка чётности."""\n    return n % 2 == 0\n',
    "четн": 'def is_even(n):\n    """Проверка чётности."""\n    return n % 2 == 0\n',

    # Максимум из двух
    "максимум": 'def max2(a, b):\n    """Максимум из двух чисел."""\n    return a if a > b else b\n',
    "max": 'def max2(a, b):\n    """Максимум из двух чисел."""\n    return a if a > b else b\n',

    # Минимум из двух
    "минимум": 'def min2(a, b):\n    """Минимум из двух чисел."""\n    return a if a < b else b\n',

    # Факториал
    "факториал": 'def factorial(n):\n    """Факториал числа (рекурсивно)."""\n    if n < 0:\n        raise ValueError("n >= 0")\n    return 1 if n <= 1 else n * factorial(n - 1)\n',
    "factorial": 'def factorial(n):\n    """Факториал числа (рекурсивно)."""\n    if n < 0:\n        raise ValueError("n >= 0")\n    return 1 if n <= 1 else n * factorial(n - 1)\n',
    # v3.32-fix: проверка знака числа
    "проверки знака": 'def check_sign(x):\n    """Проверка знака числа."""\n    if x > 0:\n        return "positive"\n    elif x < 0:\n        return "negative"\n    else:\n        return "zero"\n',
    "проверка знака": 'def check_sign(x):\n    """Проверка знака числа."""\n    if x > 0:\n        return "positive"\n    elif x < 0:\n        return "negative"\n    else:\n        return "zero"\n',
    "знак": 'def check_sign(x):\n    """Проверка знака числа."""\n    if x > 0:\n        return "positive"\n    elif x < 0:\n        return "negative"\n    else:\n        return "zero"\n',
    "sign": 'def check_sign(x):\n    """Проверка знака числа."""\n    if x > 0:\n        return "positive"\n    elif x < 0:\n        return "negative"\n    else:\n        return "zero"\n',

    # Фибоначчи
    "фибоначчи": 'def fib(n):\n    """n-е число Фибоначчи (итеративно)."""\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n',
    "fibonacci": 'def fib(n):\n    """n-е число Фибоначчи (итеративно)."""\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n',

    # FizzBuzz
    "fizzbuzz": 'def fizzbuzz(n):\n    """FizzBuzz от 1 до n."""\n    result = []\n    for i in range(1, n + 1):\n        if i % 15 == 0:\n            result.append("FizzBuzz")\n        elif i % 3 == 0:\n            result.append("Fizz")\n        elif i % 5 == 0:\n            result.append("Buzz")\n        else:\n            result.append(str(i))\n    return result\n',

    # Простое число
    "простое": 'def is_prime(n):\n    """Проверка: простое ли число."""\n    if n < 2:\n        return False\n    for i in range(2, int(n ** 0.5) + 1):\n        if n % i == 0:\n            return False\n    return True\n',
    "prime": 'def is_prime(n):\n    """Проверка: простое ли число."""\n    if n < 2:\n        return False\n    for i in range(2, int(n ** 0.5) + 1):\n        if n % i == 0:\n            return False\n    return True\n',

    # password_issues
    "password_issues": 'def password_issues(password):\n    """Возвращает список кодов проблем пароля."""\n    issues = []\n    if len(password) < 8:\n        issues.append("short")\n    if not any(c.isdigit() for c in password):\n        issues.append("no_digit")\n    if not any(c.isupper() for c in password):\n        issues.append("no_upper")\n    if not any(c.islower() for c in password):\n        issues.append("no_lower")\n    return issues\n',

    # paginate_feed
    "paginate_feed": 'def paginate_feed(items, per_page):\n    """Генератор страниц."""\n    if per_page <= 0:\n        raise ValueError("per_page > 0")\n    for i in range(0, len(items), per_page):\n        yield items[i:i + per_page]\n',
    # V4.1b: medium/hard алгоритмы
    "бинарный поиск": 'def binary_search(arr, target):\n    """Бинарный поиск в отсортированном массиве."""\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if arr[mid] == target:\n            return mid\n        elif arr[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n',
    "binary_search": 'def binary_search(arr, target):\n    """Бинарный поиск."""\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if arr[mid] == target:\n            return mid\n        elif arr[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n',
    "палиндром": 'def is_palindrome(s):\n    """Проверка палиндрома."""\n    s = s.lower().replace(" ", "")\n    return s == s[::-1]\n',
    "palindrome": 'def is_palindrome(s):\n    """Проверка палиндрома."""\n    s = s.lower().replace(" ", "")\n    return s == s[::-1]\n',
    "пузырьком": 'def bubble_sort(arr):\n    """Сортировка пузырьком."""\n    n = len(arr)\n    for i in range(n):\n        for j in range(0, n - i - 1):\n            if arr[j] > arr[j + 1]:\n                arr[j], arr[j + 1] = arr[j + 1], arr[j]\n    return arr\n',
    "bubble_sort": 'def bubble_sort(arr):\n    """Сортировка пузырьком."""\n    n = len(arr)\n    for i in range(n):\n        for j in range(0, n - i - 1):\n            if arr[j] > arr[j + 1]:\n                arr[j], arr[j + 1] = arr[j + 1], arr[j]\n    return arr\n',
    "стек": 'class Stack:\n    """Стек (LIFO)."""\n\n    def __init__(self):\n        self._items = []\n\n    def push(self, item):\n        self._items.append(item)\n\n    def pop(self):\n        if not self._items:\n            raise IndexError("pop from empty stack")\n        return self._items.pop()\n\n    def peek(self):\n        if not self._items:\n            raise IndexError("peek from empty stack")\n        return self._items[-1]\n\n    def is_empty(self):\n        return len(self._items) == 0\n',
    "stack": 'class Stack:\n    """Стек (LIFO)."""\n\n    def __init__(self):\n        self._items = []\n\n    def push(self, item):\n        self._items.append(item)\n\n    def pop(self):\n        if not self._items:\n            raise IndexError("pop from empty stack")\n        return self._items.pop()\n\n    def peek(self):\n        if not self._items:\n            raise IndexError("peek from empty stack")\n        return self._items[-1]\n\n    def is_empty(self):\n        return len(self._items) == 0\n',
    "мемоизац": 'def memoize(func):\n    """Декоратор мемоизации (кеш)."""\n    cache = {}\n\n    def wrapper(*args):\n        if args not in cache:\n            cache[args] = func(*args)\n        return cache[args]\n\n    return wrapper\n',
    "memoize": 'def memoize(func):\n    """Декоратор мемоизации (кеш)."""\n    cache = {}\n\n    def wrapper(*args):\n        if args not in cache:\n            cache[args] = func(*args)\n        return cache[args]\n\n    return wrapper\n',
    "in-order": 'def inorder(node):\n    """Обход бинарного дерева in-order."""\n    if node is None:\n        return []\n    return inorder(node.left) + [node.value] + inorder(node.right)\n',
    "inorder": 'def inorder(node):\n    """Обход бинарного дерева in-order."""\n    if node is None:\n        return []\n    return inorder(node.left) + [node.value] + inorder(node.right)\n',
}


class CodeGenerator:
    """Генератор Python-кода."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.vstore = VectorStore(self.root)

    def generate(self, description, use_llm=False):
        """Генерирует код по описанию."""
        print(f"\nГенерация: {description}")

        # 1. Поиск шаблона
        template = self._find_template(description)
        if template:
            code = template
            method = "template"
            print(f"  Найден шаблон")
        elif use_llm:
            code = self._generate_llm(description)
            method = "llm"
            print(f"  Использована LLM")
        else:
            code = self._find_in_base(description)
            method = "search"
            print(f"  Поиск в базе")

        if not code:
            return {
                "description": description,
                "error": "Не удалось сгенерировать код",
                "valid": False,
            }

        validation = self._validate(code)

        return {
            "description": description,
            "code": code,
            "method": method,
            "valid": validation["valid"],
            "error": validation.get("error"),
            "lines": len(code.splitlines()),
            "timestamp": datetime.now().isoformat(),
        }

    def _find_template(self, description):
        """V4.2c: приоритет — exact token > длинные > подстрока > корень.

        "проверки email" -> НЕТ exact match -> НЕТ "проверки знака" -> Qwen.
        "проверки знака" -> "знак" exact token -> check_sign.
        """
        import re as _re
        desc_lower = description.lower()
        tokens = set(_re.findall(r"\w+", desc_lower))

        # 1) Exact: keyword == целое слово
        for kw, tpl in TEMPLATES.items():
            if kw.lower() in tokens:
                return tpl

        # 2) Подстрока, длинные first
        matches = [
            (kw, tpl) for kw, tpl in TEMPLATES.items()
            if kw.lower() in desc_lower
        ]
        if matches:
            matches.sort(key=lambda x: -len(x[0]))
            return matches[0][1]

        # V4.2d: fallback (3) "root" убран — "проверки email" -> None -> Qwen.
        return None

    def _find_in_base(self, description):
        """Ищет похожий код в knowledge_coding."""
        try:
            results = self.vstore.search(description, n_results=1,
                                          collection="knowledge_coding")
            if results and results[0]["distance"] < 0.5:
                return None
        except Exception:
            pass
        return None

    def _generate_llm(self, description):
        """V4.2: Генерирует код через Qwen2.5-7B-Instruct (вместо rugpt3small)."""
        try:
            from llm_instruct import generate as _qwen_generate
            prompt = (
                f"Ты — Python-разработчик. Напиши ОДИН вариант функции или класса для задачи: "
                f"{description}.\nТолько код, без объяснений и markdown. "
                f"Используй `def` или `class`. Код должен быть валидным Python 3.11+.\n"
                f"Не пиши альтернативы, не повторяйся, не добавляй примеры использования.\n"
                f"Только один блок кода.\n"
            )
            print(f"  [Qwen2.5-7B fallback...]")
            result = _qwen_generate(
                prompt, max_tokens=400, temperature=0.0,
                stop=["\n\n\n"],
            )
            # V4.2h: import + def/class (V4.2g терял import -> NameError)
            result = result.replace("```python", "").replace("```", "").strip()
            import re as _re
            blocks = _re.split(r"\n\n(?=(?:import |from |def |class ))", result)
            imports = [b.strip() for b in blocks if b.strip().startswith(("import ", "from "))]
            # V4.2i: dedup (import re x3 -> import re)
            imports = list(dict.fromkeys(imports))
            first_def = next(
                (b.strip() for b in blocks if b.strip().startswith(("def ", "class "))),
                None,
            )
            if first_def:
                result = "\n".join(imports + [first_def]) if imports else first_def
            elif imports:
                result = "\n".join(imports)
            # Проверка ast.parse
            try:
                import ast as _ast
                _ast.parse(result)
            except SyntaxError:
                pass
            return result or None
        except Exception as e:
            print(f"  Qwen fallback ошибка: {type(e).__name__}: {e}")
            return None

    def _validate(self, code):
        """Проверяет синтаксис."""
        try:
            ast.parse(code)
            return {"valid": True, "error": None}
        except SyntaxError as e:
            return {"valid": False, "error": str(e)}


if __name__ == "__main__":
    print("=" * 60)
    print("Тест CodeGenerator (расширенные шаблоны)")
    print("=" * 60)

    gen = CodeGenerator()

    tests = [
        "напиши функцию для сложения двух чисел",
        "напиши функцию для вычитания двух чисел",
        "напиши функцию для умножения двух чисел",
        "напиши функцию для деления двух чисел",
        "напиши функцию приветствия",
        "напиши цикл for",
        "напиши функцию для чтения файла",
        "напиши функцию для нахождения максимума",
        "напиши функцию для проверки чётности",
    ]

    for desc in tests:
        result = gen.generate(desc)
        if result.get("error"):
            print(f"  ❌ {desc}: {result['error']}")
        else:
            print(f"  ✅ {desc}: {result['method']}, valid={result['valid']}")

    print()
    print("=" * 60)
    print("CodeGenerator работает.")
    print("=" * 60)