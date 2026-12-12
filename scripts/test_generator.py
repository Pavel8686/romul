"""V4.4: TestGenerator — pytest-тесты для кода.
Вход: code, description. Выход: tests (строки).
Логика: шаблоны с (?P<fn>) + Qwen fallback.
"""
from pathlib import Path
import re


# Шаблоны: (regex с (?P<fn>...), тест с {fn})
TEMPLATES = [
    (r"def (?P<fn>add\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(2, 3) == 5
    assert {fn}(-1, 1) == 0
    assert {fn}(0, 0) == 0
"""),
    (r"def (?P<fn>is_even\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(2) is True
    assert {fn}(3) is False
    assert {fn}(0) is True
"""),
    (r"def (?P<fn>is_palindrome\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("abba") is True
    assert {fn}("abc") is False
    assert {fn}("a") is True
"""),
    (r"def (?P<fn>binary_search\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}([1, 2, 3, 4, 5], 3) == 2
    assert {fn}([1, 2, 3, 4, 5], 1) == 0
    assert {fn}([1, 2, 3, 4, 5], 6) == -1
"""),
    (r"def (?P<fn>bubble_sort\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}([3, 1, 2]) == [1, 2, 3]
    assert {fn}([]) == []
    assert {fn}([1]) == [1]
"""),
    (r"def (?P<fn>factorial\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(0) == 1
    assert {fn}(1) == 1
    assert {fn}(5) == 120
"""),
    (r"def (?P<fn>fib\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(0) == 0
    assert {fn}(1) == 1
    assert {fn}(10) == 55
"""),
    (r"def (?P<fn>is_prime\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(2) is True
    assert {fn}(3) is True
    assert {fn}(4) is False
    assert {fn}(1) is False
"""),
    (r"def (?P<fn>max_of_two\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(2, 3) == 3
    assert {fn}(-1, 1) == 1
    assert {fn}(5, 5) == 5
"""),
    (r"class (?P<fn>Stack\w*)\b", """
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
    (r"class (?P<fn>CSVParser\w*)\b", """
def test_{fn}(tmp_path):
    p = tmp_path / "test.csv"
    p.write_text("a,b\\n1,2\\n3,4\\n", encoding="utf-8")
    parser = {fn}(str(p))
    rows = parser.parse()
    assert len(rows) == 2
    assert rows[0]["a"] == "1"
"""),
    (r"def (?P<fn>validate_email\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("test@example.com") is True
    assert {fn}("bad-email") is False
"""),
    # V4.4.3: merge_sort, Queue, memo_fib
    (r"def (?P<fn>merge_sort\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}([3, 1, 2]) == [1, 2, 3]
    assert {fn}([]) == []
    assert {fn}([1]) == [1]
    assert {fn}([5, 2, 8, 1, 9]) == [1, 2, 5, 8, 9]
"""),
    (r"class (?P<fn>Queue\w*)\b", """
def test_{fn}():
    q = {fn}()
    assert q.is_empty() is True
    q.enqueue(1)
    q.enqueue(2)
    assert q.is_empty() is False
    assert q.dequeue() == 1
    assert q.dequeue() == 2
    assert q.is_empty() is True
"""),
    (r"def (?P<fn>fib\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(0) == 0
    assert {fn}(1) == 1
    assert {fn}(10) == 55
    assert {fn}(20) == 6765
"""),
    # V4.17.2: реальные задачи
    (r"def (?P<fn>(?:read_)?csv_sum\w*|sum_column\w*)\([^)]+\)", """
def test_{fn}(tmp_path):
    p = tmp_path / "test.csv"
    p.write_text("a,b\\n1,2\\n3,4\\n", encoding="utf-8")
    result = {fn}(str(p), "a")
    assert result == 4
"""),
    (r"def (?P<fn>(?:is_valid_|validate_)email\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("test@example.com") is True
    assert {fn}("bad-email") is False
    assert {fn}("user.name+tag@domain.co.uk") is True
"""),
    (r"def (?P<fn>count_words\w*|word_count\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("hello world") == 2
    assert {fn}("") == 0
    assert {fn}("one two three four") == 4
"""),
    (r"def (?P<fn>(?:sieve_of_eratosthenes|find_primes|primes_up_to)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(10) == [2, 3, 5, 7]
    assert {fn}(2) == [2]
    assert {fn}(1) == []
"""),
    (r"def (?P<fn>reverse_string\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("abc") == "cba"
    assert {fn}("") == ""
    assert {fn}("a") == "a"
"""),
    (r"def (?P<fn>count_vowels\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("hello") == 2
    assert {fn}("AEIOU") == 5
    assert {fn}("xyz") == 0
"""),

    # V4.20.2: +5 шаблонов (quicksort, bfs, dfs, dijkstra, kmp_search)
    (r"def (?P<fn>quicksort\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}([3, 1, 2]) == [1, 2, 3]
    assert {fn}([]) == []
    assert {fn}([1]) == [1]
"""),
    (r"def (?P<fn>bfs\w*)\([^)]+\)", """
def test_{fn}():
    graph = {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}
    assert {fn}(graph, "A") == ["A", "B", "C", "D"]
"""),
    (r"def (?P<fn>dfs\w*)\([^)]+\)", """
def test_{fn}():
    graph = {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}
    result = {fn}(graph, "A")
    assert "A" in result and "B" in result and "D" in result
"""),
    (r"def (?P<fn>dijkstra\w*)\([^)]+\)", """
def test_{fn}():
    graph = {"A": {"B": 1, "C": 4}, "B": {"C": 2}, "C": {}}
    dist = {fn}(graph, "A")
    assert dist["A"] == 0
    assert dist["B"] == 1
    assert dist["C"] == 3
"""),
    (r"def (?P<fn>kmp_search\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("hello world", "world") == 6
    assert {fn}("hello", "xyz") == -1
"""),

    # V4.20.3: +2 шаблона (gcd, unique_chars)
    (r"def (?P<fn>(?:gcd|greatest_common_divisor|find_gcd)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(12, 8) == 4
    assert {fn}(100, 75) == 25
    assert {fn}(7, 13) == 1
"""),
    (r"def (?P<fn>(?:unique_chars|count_unique|unique_chars_count)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("abcabc") == 3
    assert {fn}("") == 0
    assert {fn}("aaa") == 1
"""),

    # V4.20.4: +20 шаблонов (типичные Python-задачи)
    (r"def (?P<fn>(?:sum_digits|digit_sum|sum_of_digits)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(123) == 6
    assert {fn}(0) == 0
    assert {fn}(999) == 27
"""),
    (r"def (?P<fn>(?:reverse_words|reverse_word_order)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("hello world") == "world hello"
    assert {fn}("a b c") == "c b a"
"""),
    (r"def (?P<fn>(?:anagram|is_anagram)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("listen", "silent") is True
    assert {fn}("hello", "world") is False
"""),
    (r"def (?P<fn>(?:fizzbuzz|fizz_buzz)\w*)\([^)]*\)", """
def test_{fn}():
    result = {fn}(15)
    assert result[2] == "Fizz"      # 3
    assert result[4] == "Buzz"      # 5
    assert result[14] == "FizzBuzz" # 15
"""),
    (r"def (?P<fn>(?:max_subarray|kadane|max_subarray_sum)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6
    assert {fn}([1, 2, 3]) == 6
    assert {fn}([-1, -2, -3]) == -1
"""),
    (r"def (?P<fn>(?:longest_common_prefix|lcp)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(["flower", "flow", "flight"]) == "fl"
    assert {fn}(["dog", "racecar", "car"]) == ""
    assert {fn}(["a"]) == "a"
"""),
    (r"def (?P<fn>(?:two_sum|pair_sum)\w*)\([^)]+\)", """
def test_{fn}():
    result = {fn}([2, 7, 11, 15], 9)
    assert result in ([0, 1], (0, 1))
"""),
    (r"def (?P<fn>(?:is_armstrong|armstrong)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(153) is True
    assert {fn}(370) is True
    assert {fn}(123) is False
"""),
    (r"def (?P<fn>(?:is_leap_year|leap_year)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(2024) is True
    assert {fn}(1900) is False
    assert {fn}(2000) is True
"""),
    (r"def (?P<fn>(?:flatten|flatten_list)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}([1, [2, [3, 4]], 5]) == [1, 2, 3, 4, 5]
    assert {fn}([]) == []
"""),
    (r"def (?P<fn>(?:is_balanced|balanced_brackets|check_brackets)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("()[]{}") is True
    assert {fn}("(]") is False
    assert {fn}("([{}])") is True
"""),
    (r"def (?P<fn>(?:remove_duplicates|dedup|unique_list)\w*)\([^)]+\)", """
def test_{fn}():
    assert list({fn}([1, 2, 2, 3, 1])) == [1, 2, 3]
    assert list({fn}([])) == []
"""),
    (r"def (?P<fn>(?:is_anagram_palindrome|palindrome_permutation)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("Tact Coa") is True
    assert {fn}("hello") is False
"""),
    (r"def (?P<fn>(?:title_case|to_title_case)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("hello world") == "Hello World"
    assert {fn}("HELLO") == "Hello"
"""),
    (r"def (?P<fn>(?:count_char|char_count|count_chars)\w*)\([^)]+\)", """
def test_{fn}():
    result = {fn}("hello")
    assert result.get("l") == 2
    assert result.get("h") == 1
"""),
    (r"def (?P<fn>(?:is_power_of_two|power_of_two)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(1) is True
    assert {fn}(2) is True
    assert {fn}(3) is False
    assert {fn}(16) is True
"""),
    (r"def (?P<fn>(?:binary_to_decimal|bin_to_dec)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}("1010") == 10
    assert {fn}("1111") == 15
"""),
    (r"def (?P<fn>(?:decimal_to_binary|dec_to_bin)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}(10) == "1010"
    assert {fn}(15) == "1111"
"""),
    (r"def (?P<fn>(?:second_largest|find_second_largest)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}([1, 5, 3, 4]) == 4
    assert {fn}([10, 10, 9]) == 9
"""),
    (r"def (?P<fn>(?:chunk_list|chunk|batch_list)\w*)\([^)]+\)", """
def test_{fn}():
    assert {fn}([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert {fn}([], 2) == []
"""),
]

# V4.20.4: русские описания → английские имена шаблонов
# Используется в TestGenerator.generate, если по code (regex) шаблон не найден
DESCRIPTION_SYNONYMS = [
    # (regex по описанию, regex по имени функции)
    (r"простых? чисел|простые числа|sieve", r"(?:sieve_of_eratosthenes|find_primes|get_primes|primes_up_to|primes)\w*"),
    (r"количеств[оа] слов|подсчёт.*слов|count.*words", r"(?:count_words|word_count)\w*"),
    (r"наибольш.*общ.*делител|НОД|gcd", r"(?:gcd|greatest_common_divisor|find_gcd)\w*"),
    (r"уникальн.*символ|unique.*char", r"(?:unique_chars|count_unique|unique_chars_count)\w*"),
    (r"гл[ая]сн|vowel", r"(?:count_vowels|vowels_count|count_vowel)\w*"),
    (r"прост.*факториал|factorial", r"factorial\w*"),
    (r"сортировк.*слияни|merge.*sort", r"merge_sort\w*"),
    (r"быстр.*сортировк|quick.*sort", r"quicksort\w*"),
    (r"пузырьк|bubble", r"bubble_sort\w*"),
    (r"бинарн.*поиск|binary.*search", r"binary_search\w*"),
    (r"палиндром|palindrome", r"is_palindrome\w*"),
    (r"чётн|even", r"is_even\w*"),
    (r"прост.*числ|prime", r"is_prime\w*"),
    (r"сумм.*цифр|digit.*sum", r"(?:sum_digits|digit_sum|sum_of_digits)\w*"),
    (r"переворот.*слов|reverse.*word", r"(?:reverse_words|reverse_word_order)\w*"),
    (r"анаграмм|anagram", r"(?:anagram|is_anagram)\w*"),
    (r"fizzbuzz|fizz.*buzz", r"(?:fizzbuzz|fizz_buzz)\w*"),
    (r"максимальн.*подмассив|max.*subarray|kadane", r"(?:max_subarray|kadane|max_subarray_sum)\w*"),
    (r"общ.*префикс|common.*prefix", r"(?:longest_common_prefix|lcp)\w*"),
    (r"армстронг|armstrong", r"(?:is_armstrong|armstrong)\w*"),
    (r"високосн|leap.*year", r"(?:is_leap_year|leap_year)\w*"),
    (r"плоск.*список|flatten", r"(?:flatten|flatten_list)\w*"),
    (r"сбалансированн.*скобк|balanced.*bracket", r"(?:is_balanced|balanced_brackets|check_brackets)\w*"),
    (r"удал.*дубликат|remove.*duplicate|dedup", r"(?:remove_duplicates|dedup|unique_list)\w*"),
    (r"степен.*двойк|power.*two", r"(?:is_power_of_two|power_of_two)\w*"),
    (r"двоичн.*десятичн|binary.*decimal", r"(?:binary_to_decimal|bin_to_dec)\w*"),
    (r"второй.*максимум|second.*largest", r"(?:second_largest|find_second_largest)\w*"),
]




class TestGenerator:
    """Генерирует pytest-тесты для кода."""

    def __init__(self, root=None):
        self.root = Path(root) if root else Path(__file__).resolve().parent.parent

    def generate(self, code: str, description: str = "") -> str:
        if not code or not code.strip():
            return ""
        # Шаг 1: по code (regex)
        for pattern, test_template in TEMPLATES:
            m = re.search(pattern, code)
            if m:
                fn = m.group("fn")
                return test_template.format(fn=fn).strip()
        # Шаг 2 (V4.20.4): по description через DESCRIPTION_SYNONYMS
        real_fn = None
        m_real = re.search(r"def\s+(\w+)", code)
        if m_real:
            real_fn = m_real.group(1)
        if description and "DESCRIPTION_SYNONYMS" in globals():
            for desc_pat, name_pat in DESCRIPTION_SYNONYMS:
                if re.search(desc_pat, description, re.IGNORECASE):
                    fake_name = name_pat.split("|")[0].lstrip("(?:")
                    fake_code = f"def {fake_name}(x): pass"
                    for pattern, test_template in TEMPLATES:
                        m2 = re.search(pattern, fake_code)
                        if m2:
                            fn = real_fn or fake_name
                            return test_template.format(fn=fn).strip()
        # Без шаблона — пустая строка
        return ""


if __name__ == "__main__":
    tg = TestGenerator()
    for code in [
        "def add(a, b):\n    return a + b\n",
        "def add_numbers(x, y):\n    return x + y\n",
        "def is_even(n):\n    return n % 2 == 0\n",
        "class Stack:\n    def __init__(self):\n        self._items = []\n",
        "class CSVParser:\n    def __init__(self, file_path):\n        pass\n",
    ]:
        print(f"\n=== Code: {code[:40]!r} ===")
        print(tg.generate(code))
