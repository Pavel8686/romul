"""Расширение StrongTestGenerator v2: исправлены баги + 13 новых спецификаций."""
from pathlib import Path

src = Path(r"G:\Romul\scripts\strong_test_generator.py")
txt = src.read_text(encoding="utf-8")

# --- FIX 1: поддержка классов (Stack/Queue) ---
old_re = 'r"def\\s+(\\w+)"'
new_re = 'r"(?:def|class)\\s+(\\w+)"'
if old_re in txt:
    txt = txt.replace(old_re, new_re, 1)
    print("FIX 1: generate() теперь находит class, а не только def")
elif new_re in txt:
    print("FIX 1: уже применён")
else:
    print("FIX 1 WARN: паттерн не найден")

# --- Идемпотентность ---
if 'SPECS["unique_chars"]' in txt:
    print("Спецификации уже добавлены — выход")
    src.write_text(txt, encoding="utf-8")
    raise SystemExit(0)

marker = "class StrongTestGenerator:"
idx = txt.find(marker)
if idx == -1:
    print("ERROR: marker not found")
    raise SystemExit(2)

new_specs = '''
SPECS["unique_chars"] = {
    "alias": r"unique[_ ]?char|count[_ ]?unique|уникальн.*символ",
    "tests": """
def test_{fn}():
    assert {fn}("abcabc") == 3
    assert {fn}("") == 0
    assert {fn}("aaa") == 1
    assert {fn}("abcdef") == 6
    assert {fn}("aA") == 2
""",
}

SPECS["password_issues"] = {
    "alias": r"password.*issues|пароль.*проблем|validate.*password",
    "tests": """
def test_{fn}():
    assert {fn}("short") == ["short", "no_digit", "no_upper"]
    assert {fn}("ValidPass123") == []
    assert {fn}("nouppercase1") == ["no_upper"]
    assert {fn}("NOLOWERCASE1") == ["no_lower"]
    assert {fn}("nodigits") == ["no_digit", "no_upper"]
    assert {fn}("Ab1") == ["short"]
""",
}

SPECS["paginate_feed"] = {
    "alias": r"paginate.*feed|пагинация|batch.*items",
    "tests": """
def test_{fn}():
    assert list({fn}([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]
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
    assert {fn}("aaaa", "aa") == 0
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
    assert {fn}(-0.5) == "negative"
""",
}

SPECS["memoize"] = {
    "alias": r"memoize|мемоизац|cache.*decorator",
    "tests": """
def test_{fn}():
    calls = []
    @{fn}
    def slow(x):
        calls.append(x)
        return x * 2
    assert slow(3) == 6
    assert slow(3) == 6
    assert len(calls) == 1
    assert slow(4) == 8
    assert len(calls) == 2
""",
}

SPECS["inorder"] = {
    "alias": r"inorder|in.*order|обход.*дерева",
    "tests": """
def test_{fn}():
    class Node:
        def __init__(self, value, left=None, right=None):
            self.value = value
            self.val = value
            self.left = left
            self.right = right
    tree = Node(1, Node(2), Node(3))
    assert {fn}(tree) == [2, 1, 3]
    assert {fn}(None) == []
""",
}

SPECS["binary_to_decimal"] = {
    "alias": r"binary_to_decimal|bin_to_dec|двоичн.*десятичн",
    "tests": """
def test_{fn}():
    assert {fn}("1010") == 10
    assert {fn}("1111") == 15
    assert {fn}("0") == 0
    assert {fn}("1") == 1
""",
}

SPECS["decimal_to_binary"] = {
    "alias": r"decimal_to_binary|dec_to_bin|десятичн.*двоичн",
    "tests": """
def test_{fn}():
    assert {fn}(10) == "1010"
    assert {fn}(15) == "1111"
    assert {fn}(0) == "0"
    assert {fn}(1) == "1"
""",
}

SPECS["is_anagram_palindrome"] = {
    "alias": r"is_anagram_palindrome|palindrome_permutation|перестановк.*палиндром",
    "tests": """
def test_{fn}():
    assert {fn}("Tact Coa") is True
    assert {fn}("hello") is False
    assert {fn}("aabb") is True
    assert {fn}("") is True
""",
}

SPECS["read_file"] = {
    "alias": r"read_file|чтение.*файла",
    "tests": """
def test_{fn}(tmp_path):
    p = tmp_path / "test.txt"
    p.write_text("hello", encoding="utf-8")
    assert {fn}(str(p)) == "hello"
""",
}

SPECS["write_file"] = {
    "alias": r"write_file|запись.*файла",
    "tests": """
def test_{fn}(tmp_path):
    p = tmp_path / "out.txt"
    {fn}(str(p), "test content")
    assert p.read_text(encoding="utf-8") == "test content"
""",
}
'''

txt = txt[:idx] + new_specs + "\n" + txt[idx:]
src.write_text(txt, encoding="utf-8")
print(f"written: {src} ({src.stat().st_size} bytes)")
print("added 13 specs (исправлены password_issues, inorder, memoize)")
