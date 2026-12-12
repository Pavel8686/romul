"""V4.4.1: test_generator.py — перезапись целиком (regex [^)]+).
Идемпотентно. Бэкап: scripts/test_generator.py.bak.v441b
"""
import shutil
from pathlib import Path

TG = Path("scripts/test_generator.py")
BAK = Path("scripts/test_generator.py.bak.v441b")

NEW_CONTENT = '''"""V4.4: TestGenerator — pytest-тесты для кода.
Вход: code, description. Выход: tests (строки).
Логика: шаблоны для простых (add, is_even, binary_search) + Qwen для остальных.
"""
from pathlib import Path
import re


# Шаблоны тестов (regex [^)]+ для любых аргументов)
TEMPLATES = [
    (r"def add\\w*\\([^)]+\\)", """
def test_add():
    assert add(2, 3) == 5
    assert add(-1, 1) == 0
    assert add(0, 0) == 0
"""),
    (r"def is_even\\w*\\([^)]+\\)", """
def test_is_even():
    assert is_even(2) is True
    assert is_even(3) is False
    assert is_even(0) is True
"""),
    (r"def is_palindrome\\w*\\([^)]+\\)", """
def test_is_palindrome():
    assert is_palindrome("abba") is True
    assert is_palindrome("abc") is False
    assert is_palindrome("a") is True
"""),
    (r"def binary_search\\w*\\([^)]+\\)", """
def test_binary_search():
    assert binary_search([1, 2, 3, 4, 5], 3) == 2
    assert binary_search([1, 2, 3, 4, 5], 1) == 0
    assert binary_search([1, 2, 3, 4, 5], 6) == -1
"""),
    (r"def bubble_sort\\w*\\([^)]+\\)", """
def test_bubble_sort():
    assert bubble_sort([3, 1, 2]) == [1, 2, 3]
    assert bubble_sort([]) == []
    assert bubble_sort([1]) == [1]
"""),
    (r"def factorial\\w*\\([^)]+\\)", """
def test_factorial():
    assert factorial(0) == 1
    assert factorial(1) == 1
    assert factorial(5) == 120
"""),
    (r"def fib\\w*\\([^)]+\\)", """
def test_fib():
    assert fib(0) == 0
    assert fib(1) == 1
    assert fib(10) == 55
"""),
    (r"def is_prime\\w*\\([^)]+\\)", """
def test_is_prime():
    assert is_prime(2) is True
    assert is_prime(3) is True
    assert is_prime(4) is False
    assert is_prime(1) is False
"""),
    (r"def max_of_two\\w*\\([^)]+\\)", """
def test_max_of_two():
    assert max_of_two(2, 3) == 3
    assert max_of_two(-1, 1) == 1
    assert max_of_two(5, 5) == 5
"""),
    (r"class Stack\\b", """
def test_stack():
    s = Stack()
    assert s.is_empty() is True
    s.push(1)
    s.push(2)
    assert s.peek() == 2
    assert s.pop() == 2
    assert s.pop() == 1
    assert s.is_empty() is True
"""),
    (r"class CSVParser\\b", """
def test_csv_parser(tmp_path):
    p = tmp_path / "test.csv"
    p.write_text("a,b\\\\n1,2\\\\n3,4\\\\n", encoding="utf-8")
    parser = CSVParser(str(p))
    rows = parser.parse()
    assert len(rows) == 2
    assert rows[0]["a"] == "1"
"""),
    (r"def validate_email\\w*\\([^)]+\\)", """
def test_validate_email():
    assert validate_email("test@example.com") is True
    assert validate_email("bad-email") is False
"""),
]


class TestGenerator:
    """Генерирует pytest-тесты для кода."""

    def __init__(self, root=None):
        self.root = Path(root) if root else Path(__file__).resolve().parent.parent

    def generate(self, code: str, description: str = "") -> str:
        if not code or not code.strip():
            return ""
        for pattern, test_code in TEMPLATES:
            if re.search(pattern, code):
                return test_code.strip()
        try:
            from llm_instruct import generate as _qwen_generate
            prompt = (
                f"Напиши pytest-тесты для следующего Python-кода. "
                f"Только код тестов, без объяснений и markdown.\\n\\n"
                f"Код:\\n{code}\\n\\nТесты (pytest):\\n"
            )
            result = _qwen_generate(prompt, max_tokens=300, temperature=0.0)
            result = result.replace("```python", "").replace("```", "").strip()
            if "def test_" in result:
                result = result[result.index("def test_"):]
            return result
        except Exception as e:
            print(f"  [TestGenerator Qwen FAIL: {type(e).__name__}: {e}]")
            return ""


if __name__ == "__main__":
    tg = TestGenerator()
    for code in [
        "def add(a, b):\\n    return a + b\\n",
        "def add_numbers(x, y):\\n    return x + y\\n",
        "def is_even(n):\\n    return n % 2 == 0\\n",
        "class Stack:\\n    def __init__(self):\\n        self._items = []\\n",
    ]:
        print(f"\\n=== Code: {code[:40]!r} ===")
        print(tg.generate(code))
'''


def main():
    if not TG.exists():
        print(f"FAIL: {TG} не найден")
        return 1
    src = TG.read_text(encoding="utf-8")
    if "V4.4.1: более общие regex" in src or "[^)]+" in src:
        print("OK: V4.4.1 уже применён (или похожий)")
        return 0
    if not BAK.exists():
        shutil.copy2(TG, BAK)
        print(f"Бэкап: {BAK}")
    TG.write_text(NEW_CONTENT, encoding="utf-8")
    print(f"OK: {TG} перезаписан (V4.4.1)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())