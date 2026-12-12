import ast
from pathlib import Path

CG = Path("scripts/code_generator.py")
src = CG.read_text(encoding="utf-8")

# Найти TEMPLATES (с учётом строк)
start = src.find("TEMPLATES = {")
assert start >= 0
depth = 0
end = -1
in_str = None
i = start
while i < len(src):
    c = src[i]
    if in_str:
        if c == "\\":
            i += 2
            continue
        if c == in_str:
            in_str = None
        i += 1
        continue
    if c in ("'", '"'):
        in_str = c
        i += 1
        continue
    if c == "{":
        depth += 1
    elif c == "}":
        depth -= 1
        if depth == 0:
            end = i
            break
    i += 1
assert end > 0, "TEMPLATES end not found"
print(f"TEMPLATES: {start}..{end}")

new_templates = '''
    # Максимум из двух
    "максимум": 'def max2(a, b):\\n    """Максимум из двух чисел."""\\n    return a if a > b else b\\n',
    "max": 'def max2(a, b):\\n    """Максимум из двух чисел."""\\n    return a if a > b else b\\n',

    # Минимум из двух
    "минимум": 'def min2(a, b):\\n    """Минимум из двух чисел."""\\n    return a if a < b else b\\n',

    # Факториал
    "факториал": 'def factorial(n):\\n    """Факториал числа (рекурсивно)."""\\n    if n < 0:\\n        raise ValueError("n >= 0")\\n    return 1 if n <= 1 else n * factorial(n - 1)\\n',
    "factorial": 'def factorial(n):\\n    """Факториал числа (рекурсивно)."""\\n    if n < 0:\\n        raise ValueError("n >= 0")\\n    return 1 if n <= 1 else n * factorial(n - 1)\\n',

    # Фибоначчи
    "фибоначчи": 'def fib(n):\\n    """n-е число Фибоначчи (итеративно)."""\\n    a, b = 0, 1\\n    for _ in range(n):\\n        a, b = b, a + b\\n    return a\\n',
    "fibonacci": 'def fib(n):\\n    """n-е число Фибоначчи (итеративно)."""\\n    a, b = 0, 1\\n    for _ in range(n):\\n        a, b = b, a + b\\n    return a\\n',

    # FizzBuzz
    "fizzbuzz": 'def fizzbuzz(n):\\n    """FizzBuzz от 1 до n."""\\n    result = []\\n    for i in range(1, n + 1):\\n        if i % 15 == 0:\\n            result.append("FizzBuzz")\\n        elif i % 3 == 0:\\n            result.append("Fizz")\\n        elif i % 5 == 0:\\n            result.append("Buzz")\\n        else:\\n            result.append(str(i))\\n    return result\\n',

    # Простое число
    "простое": 'def is_prime(n):\\n    """Проверка: простое ли число."""\\n    if n < 2:\\n        return False\\n    for i in range(2, int(n ** 0.5) + 1):\\n        if n % i == 0:\\n            return False\\n    return True\\n',
    "prime": 'def is_prime(n):\\n    """Проверка: простое ли число."""\\n    if n < 2:\\n        return False\\n    for i in range(2, int(n ** 0.5) + 1):\\n        if n % i == 0:\\n            return False\\n    return True\\n',

    # password_issues
    "password_issues": 'def password_issues(password):\\n    """Возвращает список кодов проблем пароля."""\\n    issues = []\\n    if len(password) < 8:\\n        issues.append("short")\\n    if not any(c.isdigit() for c in password):\\n        issues.append("no_digit")\\n    if not any(c.isupper() for c in password):\\n        issues.append("no_upper")\\n    if not any(c.islower() for c in password):\\n        issues.append("no_lower")\\n    return issues\\n',

    # paginate_feed
    "paginate_feed": 'def paginate_feed(items, per_page):\\n    """Генератор страниц."""\\n    if per_page <= 0:\\n        raise ValueError("per_page > 0")\\n    for i in range(0, len(items), per_page):\\n        yield items[i:i + per_page]\\n',
'''

new_src = src[:end] + new_templates + src[end:]

CG.with_suffix(".py.bak_before_templates").write_text(src, encoding="utf-8")
CG.write_text(new_src, encoding="utf-8")
print("written")

ast.parse(new_src)
print("SYNTAX OK")
