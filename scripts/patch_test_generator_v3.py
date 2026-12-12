"""V4.4.2: test_generator.py — захват имени функции в шаблоне.
Проблема: add_numbers -> test_add (NameError).
Фикс: группы (?P<fn>...) + format.
Идемпотентно. Бэкап: scripts/test_generator.py.bak.v442
"""
import shutil
from pathlib import Path

TG = Path("scripts/test_generator.py")
BAK = Path("scripts/test_generator.py.bak.v442")

NEW_CONTENT = '''"""V4.4: TestGenerator — pytest-тесты для кода.
Вход: code, description. Выход: tests (строки).
Логика: шаблоны с (?P<fn>) + Qwen fallback.
"""
from pathlib import Path
import re


# Шаблоны: (regex с (?P<fn>...), тест с {fn})
TEMPLATES = [
    (r"def (?P<fn>add\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(2, 3) == 5
    assert {fn}(-1, 1) == 0
    assert {fn}(0, 0) == 0
"""),
    (r"def (?P<fn>is_even\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(2) is True
    assert {fn}(3) is False
    assert {fn}(0) is True
"""),
    (r"def (?P<fn>is_palindrome\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("abba") is True
    assert {fn}("abc") is False
    assert {fn}("a") is True
"""),
    (r"def (?P<fn>binary_search\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}([1, 2, 3, 4, 5], 3) == 2
    assert {fn}([1, 2, 3, 4, 5], 1) == 0
    assert {fn}([1, 2, 3, 4, 5], 6) == -1
"""),
    (r"def (?P<fn>bubble_sort\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}([3, 1, 2]) == [1, 2, 3]
    assert {fn}([]) == []
    assert {fn}([1]) == [1]
"""),
    (r"def (?P<fn>factorial\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(0) == 1
    assert {fn}(1) == 1
    assert {fn}(5) == 120
"""),
    (r"def (?P<fn>fib\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(0) == 0
    assert {fn}(1) == 1
    assert {fn}(10) == 55
"""),
    (r"def (?P<fn>is_prime\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(2) is True
    assert {fn}(3) is True
    assert {fn}(4) is False
    assert {fn}(1) is False
"""),
    (r"def (?P<fn>max_of_two\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(2, 3) == 3
    assert {fn}(-1, 1) == 1
    assert {fn}(5, 5) == 5
"""),
    (r"class (?P<fn>Stack\\w*)\\b", """
def test_{fn}():
    s = {fn}()
    assert s.is_empty() is True
    s.push(1)
    s.push(2)
    assert s.peek() == 2
    assert s.pop() == 2
    assert s.pop() == 1
    assert s.is_empty() is True
"""),
    (r"class (?P<fn>CSVParser\\w*)\\b", """
def test_{fn}(tmp_path):
    p = tmp_path / "test.csv"
    p.write_text("a,b\\\\n1,2\\\\n3,4\\\\n", encoding="utf-8")
    parser = {fn}(str(p))
    rows = parser.parse()
    assert len(rows) == 2
    assert rows[0]["a"] == "1"
"""),
    (r"def (?P<fn>validate_email\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("test@example.com") is True
    assert {fn}("bad-email") is False
"""),
]


class TestGenerator:
    """Генерирует pytest-тесты для кода."""

    def __init__(self, root=None):
        self.root = Path(root) if root else Path(__file__).resolve().parent.parent

    def generate(self, code: str, description: str = "") -> str:
        if not code or not code.strip():
            return ""
        for pattern, test_template in TEMPLATES:
            m = re.search(pattern, code)
            if m:
                fn = m.group("fn")
                return test_template.format(fn=fn).strip()
        # Qwen fallback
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
        "class CSVParser:\\n    def __init__(self, file_path):\\n        pass\\n",
    ]:
        print(f"\\n=== Code: {code[:40]!r} ===")
        print(tg.generate(code))
'''


def main():
    if not TG.exists():
        print(f"FAIL: {TG} не найден")
        return 1
    if not BAK.exists():
        shutil.copy2(TG, BAK)
        print(f"Бэкап: {BAK}")
    TG.write_text(NEW_CONTENT, encoding="utf-8")
    print(f"OK: {TG} перезаписан (V4.4.2: capture fn)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())