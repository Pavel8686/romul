# G:\Romul\scripts\_patch_testgen_v3.py
"""+2 шаблона: gcd (НОД), unique_chars (уникальные символы)."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "test_generator.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4203"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Проверка: если gcd уже есть
if 'gcd\\w*' in text:
    print("SKIP: gcd уже есть")
    sys.exit(0)

m = re.search(r"(TEMPLATES\s*=\s*\[.*?\n\])(\s*\n\s*\n?class TestGenerator)", text, re.DOTALL)
if not m:
    print("ERROR: не найден конец TEMPLATES перед class TestGenerator")
    sys.exit(1)

end_idx = m.end(1)

NEW_BLOCK = '''
    # V4.20.3: +2 шаблона (gcd, unique_chars)
    (r"def (?P<fn>(?:gcd|greatest_common_divisor|find_gcd)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(12, 8) == 4
    assert {fn}(100, 75) == 25
    assert {fn}(7, 13) == 1
"""),
    (r"def (?P<fn>(?:unique_chars|count_unique|unique_chars_count)\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("abcabc") == 3
    assert {fn}("") == 0
    assert {fn}("aaa") == 1
"""),
'''

new_text = text[:end_idx - 1] + NEW_BLOCK + text[end_idx - 1:]
with open(path, "w", encoding="utf-8") as f:
    f.write(new_text)
print("OK: +2 шаблона (gcd, unique_chars)")