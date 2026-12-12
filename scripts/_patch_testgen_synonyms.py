# G:\Romul\scripts\_patch_testgen_synonyms.py
"""DESCRIPTION_SYNONYMS: русские описания → английские шаблоны."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "test_generator.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4204syn"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if "DESCRIPTION_SYNONYMS" in text:
    print("SKIP: DESCRIPTION_SYNONYMS уже есть")
    sys.exit(0)

# Найти TEMPLATES = [ ... ]
import re
m = re.search(r"(TEMPLATES\s*=\s*\[.*?\n\])", text, re.DOTALL)
if not m:
    print("ERROR: TEMPLATES не найден")
    sys.exit(1)

# Вставить DESCRIPTION_SYNONYMS ПОСЛЕ TEMPLATES (перед class TestGenerator)
end_idx = m.end(1)

SYNONYMS_BLOCK = '''

# V4.20.4: русские описания → английские имена шаблонов
# Используется в TestGenerator.generate, если по code (regex) шаблон не найден
DESCRIPTION_SYNONYMS = [
    # (regex по описанию, regex по имени функции)
    (r"простых? чисел|простые числа|sieve", r"(?:sieve_of_eratosthenes|find_primes|get_primes|primes_up_to|primes)\\w*"),
    (r"количеств[оа] слов|подсчёт.*слов|count.*words", r"(?:count_words|word_count)\\w*"),
    (r"наибольш.*общ.*делител|НОД|gcd", r"(?:gcd|greatest_common_divisor|find_gcd)\\w*"),
    (r"уникальн.*символ|unique.*char", r"(?:unique_chars|count_unique|unique_chars_count)\\w*"),
    (r"гл[ая]сн|vowel", r"(?:count_vowels|vowels_count|count_vowel)\\w*"),
    (r"прост.*факториал|factorial", r"factorial\\w*"),
    (r"сортировк.*слияни|merge.*sort", r"merge_sort\\w*"),
    (r"быстр.*сортировк|quick.*sort", r"quicksort\\w*"),
    (r"пузырьк|bubble", r"bubble_sort\\w*"),
    (r"бинарн.*поиск|binary.*search", r"binary_search\\w*"),
    (r"палиндром|palindrome", r"is_palindrome\\w*"),
    (r"чётн|even", r"is_even\\w*"),
    (r"прост.*числ|prime", r"is_prime\\w*"),
    (r"сумм.*цифр|digit.*sum", r"(?:sum_digits|digit_sum|sum_of_digits)\\w*"),
    (r"переворот.*слов|reverse.*word", r"(?:reverse_words|reverse_word_order)\\w*"),
    (r"анаграмм|anagram", r"(?:anagram|is_anagram)\\w*"),
    (r"fizzbuzz|fizz.*buzz", r"(?:fizzbuzz|fizz_buzz)\\w*"),
    (r"максимальн.*подмассив|max.*subarray|kadane", r"(?:max_subarray|kadane|max_subarray_sum)\\w*"),
    (r"общ.*префикс|common.*prefix", r"(?:longest_common_prefix|lcp)\\w*"),
    (r"армстронг|armstrong", r"(?:is_armstrong|armstrong)\\w*"),
    (r"високосн|leap.*year", r"(?:is_leap_year|leap_year)\\w*"),
    (r"плоск.*список|flatten", r"(?:flatten|flatten_list)\\w*"),
    (r"сбалансированн.*скобк|balanced.*bracket", r"(?:is_balanced|balanced_brackets|check_brackets)\\w*"),
    (r"удал.*дубликат|remove.*duplicate|dedup", r"(?:remove_duplicates|dedup|unique_list)\\w*"),
    (r"степен.*двойк|power.*two", r"(?:is_power_of_two|power_of_two)\\w*"),
    (r"двоичн.*десятичн|binary.*decimal", r"(?:binary_to_decimal|bin_to_dec)\\w*"),
    (r"второй.*максимум|second.*largest", r"(?:second_largest|find_second_largest)\\w*"),
]
'''

new_text = text[:end_idx] + SYNONYMS_BLOCK + text[end_idx:]

# Теперь патч generate — использовать DESCRIPTION_SYNONYMS если не найден по code
# Найти "for pattern, test_template in TEMPLATES:" и добавить fallback
OLD_LOOP = "        for pattern, test_template in TEMPLATES:"
if OLD_LOOP not in new_text:
    print("WARN: 'for pattern, test_template in TEMPLATES:' не найден")
else:
    # Показать текущий generate
    pass

with open(path, "w", encoding="utf-8") as f:
    f.write(new_text)
print("OK: DESCRIPTION_SYNONYMS добавлен")