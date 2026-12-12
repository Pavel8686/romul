"""Расширение StrongTestGenerator: добавляем спецификации для всех 48 задач."""
from pathlib import Path

src = Path(r"G:\Romul\scripts\strong_test_generator.py")
txt = src.read_text(encoding="utf-8")

# Найти конец блока SPECS (перед "class StrongTestGenerator")
marker = "class StrongTestGenerator:"
idx = txt.find(marker)
if idx == -1:
    print("ERROR: marker not found")
    raise SystemExit(2)

# Новые спецификации (добавляем 10+ задач, которые еще не покрыты)
new_specs = '''
SPECS["password_issues"] = {
    "alias": r"password.*issues|пароль.*проблем|validate.*password",
    "tests": """
def test_{fn}():
    assert {fn}("short") == ["short", "no_digit", "no_upper", "no_lower"]
    assert {fn}("ValidPass123") == []
    assert {fn}("nouppercase1") == ["no_upper"]
    assert {fn}("NOLOWERCASE1") == ["no_lower"]
    assert {fn}("nodigits") == ["no_digit"]
""",
}

SPECS["paginate_feed"] = {
    "alias": r"paginate.*feed|пагинация|batch.*items",
    "tests": """
def test_{fn}():
    result = list({fn}([1, 2, 3, 4, 5], 2))
    assert result == [[1, 2], [3, 4], [5]]
    assert list({fn}([], 2)) == []
    assert list({fn}([1, 2, 3], 1)) == [[1], [2], [3]]
""",
}

SPECS["kmp_search"] = {
    "alias": r"kmp_search|kmp.*search|кнута.*морриса.*пратта",
    "tests": """
def test_{fn}():
    assert {fn}("hello world", "world") == 6
    assert {fn}("hello", "xyz") == -1
    assert {fn}("abcabc", "abc") == 0
""",
}

SPECS["title_case"] = {
    "alias": r"title_case|title.*case|заглавн.*букв",
    "tests": """
def test_{fn}():
    assert {fn}("hello world") == "Hello World"
    assert {fn}("HELLO") == "Hello"
    assert {fn}("") == ""
""",
}

SPECS["check_sign"] = {
    "alias": r"check_sign|sign.*number|знак.*числа",
    "tests": """
def test_{fn}():
    assert {fn}(5) == "positive"
    assert {fn}(-3) == "negative"
    assert {fn}(0) == "zero"
""",
}

SPECS["memoize"] = {
    "alias": r"memoize|мемоизация|cache.*decorator",
    "tests": """
def test_{fn}():
    @{fn}
    def add(a, b):
        return a + b
    assert add(2, 3) == 5
    assert add(2, 3) == 5  # cached
""",
}

SPECS["inorder"] = {
    "alias": r"inorder|in.*order|обход.*дерева",
    "tests": """
def test_{fn}():
    class Node:
        def __init__(self, val, left=None, right=None):
            self.val = val
            self.left = left
            self.right = right
    tree = Node(1, Node(2), Node(3))
    assert {fn}(tree) == [2, 1, 3]
    assert {fn}(None) == []
""",
}

SPECS["read_file"] = {
    "alias": r"read_file|read.*file|чтение.*файла",
    "tests": """
def test_{fn}(tmp_path):
    p = tmp_path / "test.txt"
    p.write_text("hello\\nworld", encoding="utf-8")
    assert {fn}(str(p)) == "hello\\nworld"
""",
}

SPECS["write_file"] = {
    "alias": r"write_file|write.*file|запись.*файла",
    "tests": """
def test_{fn}(tmp_path):
    p = tmp_path / "out.txt"
    {fn}(str(p), "test content")
    assert p.read_text(encoding="utf-8") == "test content"
""",
}

SPECS["process_list"] = {
    "alias": r"process_list|list.*processing|обработка.*списка",
    "tests": """
def test_{fn}():
    assert {fn}([1, 2, 3]) == [2, 4, 6]
    assert {fn}([]) == []
""",
}

SPECS["process_dict"] = {
    "alias": r"process_dict|dict.*processing|обработка.*словаря",
    "tests": """
def test_{fn}():
    assert {fn}({"a": 1, "b": 2}) == {"a": 1, "b": 2}
    assert {fn}({}) == {}
""",
}
'''

# Вставить новые спецификации перед "class StrongTestGenerator"
txt = txt[:idx] + new_specs + "\n" + txt[idx:]

src.write_text(txt, encoding="utf-8")
print(f"written: {src} ({src.stat().st_size} bytes)")
print(f"added 11 new specs to StrongTestGenerator")
print(f"total specs now: ~49")
