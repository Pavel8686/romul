# G:\Romul\scripts\_patch_testgen_v4204.py
"""+20 шаблонов TestGenerator: типичные Python-задачи."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "test_generator.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4204"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Проверка: если sum_digits уже есть
if 'sum_digits\\w*' in text:
    print("SKIP: sum_digits уже есть")
    sys.exit(0)

# Найти конец TEMPLATES — "]\n\nclass TestGenerator" или "]\n\n\nclass TestGenerator"
m = re.search(r"(TEMPLATES\s*=\s*\[.*?\n\])(\s*\n\s*\n?class TestGenerator)", text, re.DOTALL)
if not m:
    print("ERROR: не найден конец TEMPLATES перед class TestGenerator")
    sys.exit(1)

end_idx = m.end(1)

NEW_BLOCK = '''
    # V4.20.4: +20 шаблонов (типичные Python-задачи)
    (r"def (?P<fn>(?:sum_digits|digit_sum|sum_of_digits)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(123) == 6
    assert {fn}(0) == 0
    assert {fn}(999) == 27
"""),
    (r"def (?P<fn>(?:reverse_words|reverse_word_order)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("hello world") == "world hello"
    assert {fn}("a b c") == "c b a"
"""),
    (r"def (?P<fn>(?:anagram|is_anagram)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("listen", "silent") is True
    assert {fn}("hello", "world") is False
"""),
    (r"def (?P<fn>(?:fizzbuzz|fizz_buzz)\\w*)\\([^)]*\\)", """
def test_{fn}():
    result = {fn}(15)
    assert result[2] == "Fizz"      # 3
    assert result[4] == "Buzz"      # 5
    assert result[14] == "FizzBuzz" # 15
"""),
    (r"def (?P<fn>(?:max_subarray|kadane|max_subarray_sum)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6
    assert {fn}([1, 2, 3]) == 6
    assert {fn}([-1, -2, -3]) == -1
"""),
    (r"def (?P<fn>(?:longest_common_prefix|lcp)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(["flower", "flow", "flight"]) == "fl"
    assert {fn}(["dog", "racecar", "car"]) == ""
    assert {fn}(["a"]) == "a"
"""),
    (r"def (?P<fn>(?:two_sum|pair_sum)\\w*)\\([^)]+\\)", """
def test_{fn}():
    result = {fn}([2, 7, 11, 15], 9)
    assert result in ([0, 1], (0, 1))
"""),
    (r"def (?P<fn>(?:is_armstrong|armstrong)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(153) is True
    assert {fn}(370) is True
    assert {fn}(123) is False
"""),
    (r"def (?P<fn>(?:is_leap_year|leap_year)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(2024) is True
    assert {fn}(1900) is False
    assert {fn}(2000) is True
"""),
    (r"def (?P<fn>(?:flatten|flatten_list)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}([1, [2, [3, 4]], 5]) == [1, 2, 3, 4, 5]
    assert {fn}([]) == []
"""),
    (r"def (?P<fn>(?:is_balanced|balanced_brackets|check_brackets)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("()[]{}") is True
    assert {fn}("(]") is False
    assert {fn}("([{}])") is True
"""),
    (r"def (?P<fn>(?:remove_duplicates|dedup|unique_list)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert list({fn}([1, 2, 2, 3, 1])) == [1, 2, 3]
    assert list({fn}([])) == []
"""),
    (r"def (?P<fn>(?:is_anagram_palindrome|palindrome_permutation)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("Tact Coa") is True
    assert {fn}("hello") is False
"""),
    (r"def (?P<fn>(?:title_case|to_title_case)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("hello world") == "Hello World"
    assert {fn}("HELLO") == "Hello"
"""),
    (r"def (?P<fn>(?:count_char|char_count|count_chars)\\w*)\\([^)]+\\)", """
def test_{fn}():
    result = {fn}("hello")
    assert result.get("l") == 2
    assert result.get("h") == 1
"""),
    (r"def (?P<fn>(?:is_power_of_two|power_of_two)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(1) is True
    assert {fn}(2) is True
    assert {fn}(3) is False
    assert {fn}(16) is True
"""),
    (r"def (?P<fn>(?:binary_to_decimal|bin_to_dec)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("1010") == 10
    assert {fn}("1111") == 15
"""),
    (r"def (?P<fn>(?:decimal_to_binary|dec_to_bin)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(10) == "1010"
    assert {fn}(15) == "1111"
"""),
    (r"def (?P<fn>(?:second_largest|find_second_largest)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}([1, 5, 3, 4]) == 4
    assert {fn}([10, 10, 9]) == 9
"""),
    (r"def (?P<fn>(?:chunk_list|chunk|batch_list)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert {fn}([], 2) == []
"""),
'''

new_text = text[:end_idx - 1] + NEW_BLOCK + text[end_idx - 1:]
with open(path, "w", encoding="utf-8") as f:
    f.write(new_text)
print("OK: +20 шаблонов")