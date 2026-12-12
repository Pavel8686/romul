"""Канонические coding-задачи + узкие alias + причина всегда + без кэш-шума."""
from pathlib import Path
import re
import sys
import inspect

ROOT = Path(r"G:\Romul")

# ---------- A. strong_test_generator: TASKS + alias ----------
stg = ROOT / "scripts" / "strong_test_generator.py"
t = stg.read_bytes().decode("utf-8-sig")

t = t.replace('"alias": r"is_prime|прост.*числ|prime",',
              '"alias": r"\\bis_prime\\b|простое число|является ли число простым",')
t = t.replace('"alias": r"add|сложени|сумм.*чисел|сложить",',
              '"alias": r"\\badd\\b|сложение двух|сумма двух",')
t = t.replace('"alias": r"sieve_of_eratosthenes|find_primes|get_primes|прост.*чисел.*список|решет",',
              '"alias": r"\\bsieve_of_eratosthenes\\b|решет|список простых|простых чисел до",')
print("aliases tightened")

TASKS = '''
TASKS = {
 "add": "Напиши функцию add(a, b), возвращающую сумму двух чисел.",
 "is_even": "Напиши функцию is_even(n): True для чётного n, иначе False.",
 "factorial": "Напиши функцию factorial(n): факториал n. Для n < 0 выбрасывай ValueError.",
 "fib": "Напиши функцию fib(n): n-е число Фибоначчи, fib(0)=0, fib(1)=1.",
 "is_prime": "Напиши функцию is_prime(n): True, если n простое число, иначе False. Для n < 2 - False.",
 "gcd": "Напиши функцию gcd(a, b): наибольший общий делитель. gcd(0, n) = n.",
 "sum_digits": "Напиши функцию sum_digits(n): сумма цифр числа n.",
 "count_vowels": "Напиши функцию count_vowels(s): количество гласных aeiou без учёта регистра.",
 "count_words": "Напиши функцию count_words(s): количество слов, разделённых пробелами.",
 "unique_chars": "Напиши функцию unique_chars(s): количество уникальных символов, регистр важен.",
 "count_char": "Напиши функцию count_char(s): словарь частот символов строки.",
 "is_palindrome": "Напиши функцию is_palindrome(s): True, если строка читается одинаково в обе стороны.",
 "reverse_string": "Напиши функцию reverse_string(s): перевёрнутая строка.",
 "reverse_words": "Напиши функцию reverse_words(s): слова в обратном порядке через пробел.",
 "anagram": "Напиши функцию anagram(a, b): True, если строки - анаграммы.",
 "fizzbuzz": "Напиши функцию fizzbuzz(n): список строк 1..n; кратные 3 - Fizz, 5 - Buzz, 15 - FizzBuzz.",
 "is_leap_year": "Напиши функцию is_leap_year(y): True, если год високосный.",
 "is_power_of_two": "Напиши функцию is_power_of_two(n): True, если n - степень двойки (n>0).",
 "binary_to_decimal": "Напиши функцию binary_to_decimal(s): десятичное значение двоичной строки.",
 "decimal_to_binary": "Напиши функцию decimal_to_binary(n): двоичная строка числа n, для 0 - '0'.",
 "two_sum": "Напиши функцию two_sum(nums, target): индексы двух чисел с суммой target. Если пары нет - ValueError.",
 "max_subarray": "Напиши функцию max_subarray(a): максимальная сумма подмассива. Для пустого списка - ValueError.",
 "remove_duplicates": "Напиши функцию remove_duplicates(xs): список без дубликатов с сохранением порядка.",
 "flatten": "Напиши функцию flatten(x): плоский список из вложенных списков.",
 "bubble_sort": "Напиши функцию bubble_sort(arr): новый отсортированный список методом пузырька.",
 "quicksort": "Напиши функцию quicksort(arr): новый отсортированный список быстрой сортировкой.",
 "merge_sort": "Напиши функцию merge_sort(arr): новый отсортированный список сортировкой слиянием.",
 "binary_search": "Напиши функцию binary_search(arr, t): индекс t в отсортированном arr или -1. Только O(log n), без arr.index.",
 "sieve_of_eratosthenes": "Напиши функцию sieve_of_eratosthenes(n): список простых чисел до n включительно.",
 "second_largest": "Напиши функцию second_largest(xs): второй по величине уникальный элемент.",
 "chunk_list": "Напиши функцию chunk_list(xs, k): список подсписков длины k, последний может быть короче.",
 "longest_common_prefix": "Напиши функцию longest_common_prefix(strs): общий префикс списка строк.",
 "is_balanced": "Напиши функцию is_balanced(s): True, если скобки ()[]{} сбалансированы.",
 "title_case": "Напиши функцию title_case(s): каждое слово с заглавной буквы, остальные строчные.",
 "check_sign": "Напиши функцию check_sign(n): 'positive', 'negative' или 'zero'.",
 "max_of_two": "Напиши функцию max_of_two(a, b): большее из двух чисел.",
 "validate_email": "Напиши функцию validate_email(s): True для email вида name@domain.tld, латиница, точка в домене обязательна.",
 "is_armstrong": "Напиши функцию is_armstrong(n): True, если сумма цифр в степени их количества равна n.",
 "Stack": "Напиши класс Stack с методами push(x), pop(), peek(), is_empty().",
 "Queue": "Напиши класс Queue с методами enqueue(x), dequeue(), is_empty().",
}
'''

if "TASKS = {" not in t:
    idx = t.find("class StrongTestGenerator:")
    t = t[:idx] + TASKS + "\n\n" + t[idx:]
    print("TASKS inserted")
else:
    print("TASKS already present")
compile(t, str(stg), "exec")
stg.write_text(t, encoding="utf-8")

# ---------- B. evolution_engine ----------
ee = ROOT / "scripts" / "evolution_engine.py"
lines = ee.read_bytes().decode("utf-8-sig").splitlines()

n = 0
for i, ln in enumerate(lines):
    if 'h.fossil_reason = fb if f < 0.5 else ""' in ln:
        lines[i] = ln.replace('fb if f < 0.5 else ""', 'fb or ""')
        n += 1
print("fossil_reason always recorded:", n)

NEW_SEED = '''    def _seed_population(self, category: str, size: int) -> list[Hypothesis]:
        if category == "finance":
            try:
                from scripts.macro_oracle import MacroOracle
                mo = MacroOracle()
                kinds = mo.kinds()
                random.shuffle(kinds)
                pop = []
                for i in range(size):
                    kind = kinds[i % len(kinds)]
                    t = mo.generate_task(kind=kind,
                                         seed=random.randint(1, 10 ** 9))
                    pop.append(Hypothesis(self._new_id("macro"), category,
                                          t["text"], generation=0, lineage=[]))
                return pop
            except Exception as e:
                print(f"[EvolutionEngine] MacroOracle seed error: {e}")
                return []
        try:
            from scripts.strong_test_generator import TASKS
            keys = list(TASKS.keys())
            random.shuffle(keys)
            pop = []
            for i in range(size):
                k = keys[i % len(keys)]
                pop.append(Hypothesis(self._new_id("task"), category,
                                      TASKS[k], generation=0, lineage=[]))
            return pop
        except Exception as e:
            print(f"[EvolutionEngine] TASKS seed error: {e}")
            return []
'''

pat = re.compile(r"^(\s*)def _seed_population\s*\(")
start = None
indent = ""
for i, ln in enumerate(lines):
    m = pat.match(ln)
    if m:
        start = i
        indent = m.group(1)
        break
if start is None:
    print("ERROR: _seed_population not found")
    raise SystemExit(2)
end = len(lines)
base = len(indent)
for j in range(start + 1, len(lines)):
    ln = lines[j]
    if not ln.strip():
        continue
    cur = len(ln) - len(ln.lstrip())
    if cur <= base and ln.lstrip().startswith(("def ", "class ", "@")):
        end = j
        break
    if cur < base:
        end = j
        break
out = []
for ln in NEW_SEED.split("\n"):
    if not ln.strip():
        out.append("")
    else:
        body = ln[4:] if ln.startswith("    ") else ln.lstrip()
        out.append(indent + body)
lines[start:end] = out
print("_seed_population replaced (lines %d..%d)" % (start + 1, end))

text = "\n".join(lines) + "\n"
compile(text, str(ee), "exec")
ee.write_text(text, encoding="utf-8")

# ---------- C. sandbox_docker: убрать кэш-шум ----------
sd = ROOT / "scripts" / "sandbox_docker.py"
s = sd.read_bytes().decode("utf-8-sig")
if '"--cache-clear",' in s:
    s = s.replace('"--cache-clear",', '"-p", "no:cacheprovider",')
    compile(s, str(sd), "exec")
    sd.write_text(s, encoding="utf-8")
    print("sandbox: cacheprovider disabled")
else:
    print("sandbox: already patched or pattern absent")

# ---------- D. повторно архивировать прозу в finance ----------
import json
fp = ROOT / "data" / "knowledge_tree" / "finance.json"
if fp.exists():
    tr = json.loads(fp.read_text(encoding="utf-8-sig"))
    nodes = tr.get("nodes", {})
    keep = {k: v for k, v in nodes.items()
            if "[MACRO_TASK]" in str(v.get("text", ""))}
    drop = {k: v for k, v in nodes.items() if k not in keep}
    if drop:
        ap = ROOT / "data" / "knowledge_tree" / "finance_legacy_prose.json"
        old = {}
        if ap.exists():
            old = json.loads(ap.read_text(encoding="utf-8-sig"))
        old.update(drop)
        ap.write_text(json.dumps(old, ensure_ascii=False, indent=2),
                      encoding="utf-8")
        tr["nodes"] = keep
        tr["verified"] = [i for i in keep if keep[i].get("status") == "verified"]
        tr["failed"] = [i for i in keep if keep[i].get("status") != "verified"]
        fp.write_text(json.dumps(tr, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print("finance prose re-archived:", len(drop))

sys.path.insert(0, str(ROOT))
from scripts.strong_test_generator import TASKS
print("TASKS count:", len(TASKS))
print("PATCH DONE")
