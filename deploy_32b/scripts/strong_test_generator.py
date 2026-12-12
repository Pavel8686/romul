"""StrongTestGenerator v2: тесты из СПЕЦИФИКАЦИИ задачи, не из кода.



Выбор набора — по description (синонимы). Имя функции — только для вызова.



Нет спецификации -> "" (fail-closed).



"""



import re
import textwrap







SPECS = {}







SPECS["sum_digits"] = {



    "alias": r"\bsum[_ ]?digits\b|\bdigit[_ ]?sum\b|сумма цифр числа|сумму цифр",



    "tests": """



def test_{fn}():



    assert {fn}(123) == 6



    assert {fn}(0) == 0



    assert {fn}(999) == 27



    assert {fn}(1001) == 2



    assert {fn}(42) == 6



    assert {fn}(12345) == 15



""",



}







SPECS["two_sum"] = {



    "alias": r"\btwo[_ ]?sum\b|\bpair[_ ]?sum\b|индексы двух чисел",



    "tests": """



def test_{fn}_basic():



    assert {fn}([2, 7, 11, 15], 9) == [0, 1]



    assert {fn}([3, 2, 4], 6) == [1, 2]



    assert {fn}([3, 3], 6) == [0, 1]







def test_{fn}_negative():



    assert {fn}([-1, -2, -3, -4, -5], -8) == [2, 4]







def test_{fn}_large():



    arr = list(range(10000))



    assert {fn}(arr, 19997) == [9998, 9999]







def test_{fn}_none():



    try:



        {fn}([1, 2, 3], 100)



    except ValueError:



        return



    raise AssertionError("expected ValueError")



""",



}







SPECS["validate_email"] = {



    "alias": r"validate[_ ]?email|is[_ ]?valid[_ ]?email|email|почт",



    "tests": """



def test_{fn}_valid():



    assert {fn}("test@example.com") is True



    assert {fn}("user.name+tag@domain.co.uk") is True







def test_{fn}_invalid():



    bad = ["bad-email", "a@@b.com", "@example.com",



           "a@.com", "a b@c.com", "a@b", ""]



    for s in bad:



        assert {fn}(s) is False, s



""",



}







SPECS["is_palindrome"] = {



    "alias": r"is[_ ]?palindrome|palindrome|палиндром",



    "tests": """



def test_{fn}():



    assert {fn}("abba") is True



    assert {fn}("abc") is False



    assert {fn}("a") is True



    assert {fn}("") is True



    assert {fn}("ab") is False



    assert {fn}("racecar") is True



    assert {fn}("abca") is False



""",



}







SPECS["binary_search"] = {



    "alias": r"binary[_ ]?search|бинарн.*поиск",



    "tests": """



def test_{fn}_found():



    assert {fn}([1, 2, 3, 4, 5], 3) == 2



    assert {fn}([1, 2, 3, 4, 5], 1) == 0



    assert {fn}([1, 2, 3, 4, 5], 6) == -1







def test_{fn}_log_time():



    class Seq:



        def __init__(self, n):



            self.n = n



            self.reads = 0



        def __len__(self):



            return self.n



        def __getitem__(self, i):



            self.reads += 1



            if self.reads > 20:



                raise AssertionError("too many reads (not O(log n))")



            return i * 2



    s = Seq(1024)



    assert {fn}(s, 100) == 50



    assert s.reads <= 20



""",



}







SPECS["remove_duplicates"] = {



    "alias": r"remove[_ ]?duplicates|dedup|unique[_ ]?list|дубликат",



    "tests": """



def test_{fn}_order():



    assert list({fn}([3, 1, 2, 3, 1])) == [3, 1, 2]



    assert list({fn}([1, 2, 2, 3, 1])) == [1, 2, 3]



    assert list({fn}([])) == []



    assert list({fn}(["b", "a", "b"])) == ["b", "a"]



""",



}







SPECS["count_char"] = {



    "alias": r"count[_ ]?char|char[_ ]?count|count[_ ]?chars|частот.*символ",



    "tests": """



def test_{fn}():



    assert {fn}("hello") == {"h": 1, "e": 1, "l": 2, "o": 1}



    assert {fn}("banana") == {"b": 1, "a": 3, "n": 2}



    assert {fn}("") == {}



""",



}







SPECS["factorial"] = {



    "alias": r"factorial|факториал",



    "tests": """



def test_{fn}():



    assert {fn}(0) == 1



    assert {fn}(1) == 1



    assert {fn}(5) == 120



    assert {fn}(6) == 720



    assert {fn}(10) == 3628800







def test_{fn}_negative():



    try:



        {fn}(-1)



    except ValueError:



        return



    raise AssertionError("expected ValueError")



""",



}







SPECS["is_leap_year"] = {



    "alias": r"is[_ ]?leap[_ ]?year|leap[_ ]?year|високосн",



    "tests": """



def test_{fn}():



    assert {fn}(2024) is True



    assert {fn}(1900) is False



    assert {fn}(2000) is True



    assert {fn}(2028) is True



    assert {fn}(2100) is False



    assert {fn}(2400) is True



    assert {fn}(2001) is False



""",



}







SPECS["count_vowels"] = {



    "alias": r"count[_ ]?vowels|vowel|гласн",



    "tests": """



def test_{fn}():



    assert {fn}("hello") == 2



    assert {fn}("AEIOU") == 5



    assert {fn}("xyz") == 0



    assert {fn}("banana") == 3



    assert {fn}("AEIOUaeiou") == 10



    assert {fn}("") == 0



""",



}







SPECS["gcd"] = {



    "alias": r"\bgcd\b|greatest[_ ]?common|нод|наибольш.*делител",



    "tests": """



def test_{fn}():



    assert {fn}(12, 8) == 4



    assert {fn}(100, 75) == 25



    assert {fn}(7, 13) == 1



    assert {fn}(54, 24) == 6



    assert {fn}(0, 5) == 5



    assert {fn}(17, 17) == 17



""",



}







SPECS["is_armstrong"] = {



    "alias": r"is[_ ]?armstrong|armstrong|армстронг",



    "tests": """



def test_{fn}():



    assert {fn}(153) is True



    assert {fn}(370) is True



    assert {fn}(123) is False



    assert {fn}(9474) is True



    assert {fn}(9475) is False



    assert {fn}(1) is True



    assert {fn}(10) is False



""",



}







SPECS["max_subarray"] = {



    "alias": r"max[_ ]?subarray|kadane|максимальн.*подмассив",



    "tests": """



def test_{fn}():



    assert {fn}([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6



    assert {fn}([1, 2, 3]) == 6



    assert {fn}([-1, -2, -3]) == -1



    assert {fn}([5, 4, -1, 7, 8]) == 23



    assert {fn}([-2, -1]) == -1



    assert {fn}([1]) == 1







def test_{fn}_empty():



    try:



        {fn}([])



    except ValueError:



        return



    raise AssertionError("expected ValueError")



""",



}







SPECS["flatten"] = {



    "alias": r"\bflatten\b|flatten[_ ]?list|плоск.*список|развернуть.*список",



    "tests": """



def test_{fn}():



    assert {fn}([1, [2, [3, 4]], 5]) == [1, 2, 3, 4, 5]



    assert {fn}([]) == []



    assert {fn}([1, [2], 3]) == [1, 2, 3]



    assert {fn}([[1], [2, [3, [4]]]]) == [1, 2, 3, 4]



    assert {fn}([1, 2, 3]) == [1, 2, 3]



""",



}















SPECS["add"] = {



    "alias": r"\badd\b|сложение двух|сумма двух",



    "tests": """



def test_{fn}_basic():



    assert {fn}(2, 3) == 5



    assert {fn}(-1, 1) == 0



    assert {fn}(0, 0) == 0







def test_{fn}_float():



    assert {fn}(1.5, 2.5) == 4.0



    assert {fn}(-0.5, 0.5) == 0.0



""",



}







SPECS["is_even"] = {



    "alias": r"is_even|чётн|четн|even|проверк.*чёт",



    "tests": """



def test_{fn}():



    assert {fn}(2) is True



    assert {fn}(3) is False



    assert {fn}(0) is True



    assert {fn}(-4) is True



    assert {fn}(-3) is False



    assert {fn}(100) is True



""",



}







SPECS["bubble_sort"] = {



    "alias": r"bubble_sort|пузырьк|сортировк.*пузыр",



    "tests": """



def test_{fn}():



    assert {fn}([3, 1, 2]) == [1, 2, 3]



    assert {fn}([]) == []



    assert {fn}([1]) == [1]



    assert {fn}([5, 2, 8, 1, 9]) == [1, 2, 5, 8, 9]



    assert {fn}([1, 1, 1]) == [1, 1, 1]



""",



}







SPECS["fib"] = {



    "alias": r"fib|фибоначчи|fibonacci",



    "tests": """



def test_{fn}():



    assert {fn}(0) == 0



    assert {fn}(1) == 1



    assert {fn}(10) == 55



    assert {fn}(20) == 6765



    assert {fn}(5) == 5



""",



}







SPECS["is_prime"] = {



    "alias": r"\bis_prime\b|простое число|является ли число простым",



    "tests": """



def test_{fn}():



    assert {fn}(2) is True



    assert {fn}(3) is True



    assert {fn}(4) is False



    assert {fn}(1) is False



    assert {fn}(17) is True



    assert {fn}(100) is False



""",



}







SPECS["max_of_two"] = {



    "alias": r"max_of_two|максимум.*двух|max2",



    "tests": """



def test_{fn}():



    assert {fn}(2, 3) == 3



    assert {fn}(-1, 1) == 1



    assert {fn}(5, 5) == 5



    assert {fn}(0, -10) == 0



""",



}







SPECS["Stack"] = {



    "alias": r"Stack|стек|stack",



    "tests": """



def test_{fn}():



    s = {fn}()



    assert s.is_empty() is True



    s.push(1)



    s.push(2)



    assert s.peek() == 2



    assert s.pop() == 2



    assert s.pop() == 1



    assert s.is_empty() is True



""",



}







SPECS["merge_sort"] = {



    "alias": r"merge_sort|сортировк.*слиян",



    "tests": """



def test_{fn}():



    assert {fn}([3, 1, 2]) == [1, 2, 3]



    assert {fn}([]) == []



    assert {fn}([1]) == [1]



    assert {fn}([5, 2, 8, 1, 9]) == [1, 2, 5, 8, 9]



""",



}







SPECS["Queue"] = {



    "alias": r"Queue|очередь|queue",



    "tests": """



def test_{fn}():



    q = {fn}()



    assert q.is_empty() is True



    q.enqueue(1)



    q.enqueue(2)



    assert q.is_empty() is False



    assert q.dequeue() == 1



    assert q.dequeue() == 2



    assert q.is_empty() is True



""",



}







SPECS["count_words"] = {



    "alias": r"count_words|word_count|количеств.*слов|подсчёт.*слов",



    "tests": """



def test_{fn}():



    assert {fn}("hello world") == 2



    assert {fn}("") == 0



    assert {fn}("one two three four") == 4



    assert {fn}("  spaces  ") == 1



""",



}







SPECS["sieve_of_eratosthenes"] = {



    "alias": r"\bsieve_of_eratosthenes\b|решет|список простых|простых чисел до",



    "tests": """



def test_{fn}():



    assert {fn}(10) == [2, 3, 5, 7]



    assert {fn}(2) == [2]



    assert {fn}(1) == []



    assert {fn}(20) == [2, 3, 5, 7, 11, 13, 17, 19]



""",



}







SPECS["reverse_string"] = {



    "alias": r"reverse_string|реверс.*строки|reverse.*string",



    "tests": """



def test_{fn}():



    assert {fn}("abc") == "cba"



    assert {fn}("") == ""



    assert {fn}("a") == "a"



    assert {fn}("hello") == "olleh"



""",



}







SPECS["quicksort"] = {



    "alias": r"quicksort|быстр.*сортировк",



    "tests": """



def test_{fn}():



    assert {fn}([3, 1, 2]) == [1, 2, 3]



    assert {fn}([]) == []



    assert {fn}([1]) == [1]



    assert {fn}([5, 2, 8, 1, 9]) == [1, 2, 5, 8, 9]



""",



}







SPECS["bfs"] = {



    "alias": r"bfs|обход.*ширин|breadth.*first",



    "tests": """



def test_{fn}():



    graph = {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}



    assert {fn}(graph, "A") == ["A", "B", "C", "D"]



""",



}







SPECS["dfs"] = {



    "alias": r"dfs|обход.*глубин|depth.*first",



    "tests": """



def test_{fn}():



    graph = {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}



    result = {fn}(graph, "A")



    assert "A" in result and "B" in result and "D" in result



""",



}







SPECS["dijkstra"] = {



    "alias": r"dijkstra|дейкстр|кратчайш.*путь",



    "tests": """



def test_{fn}():



    graph = {"A": {"B": 1, "C": 4}, "B": {"C": 2}, "C": {}}



    dist = {fn}(graph, "A")



    assert dist["A"] == 0



    assert dist["B"] == 1



    assert dist["C"] == 3



""",



}







SPECS["reverse_words"] = {



    "alias": r"reverse_words|реверс.*слов|reverse.*word",



    "tests": """



def test_{fn}():



    assert {fn}("hello world") == "world hello"



    assert {fn}("a b c") == "c b a"



    assert {fn}("single") == "single"



""",



}







SPECS["anagram"] = {



    "alias": r"anagram|is_anagram|анаграмм",



    "tests": """



def test_{fn}():



    assert {fn}("listen", "silent") is True



    assert {fn}("hello", "world") is False



    assert {fn}("abc", "cba") is True



""",



}







SPECS["fizzbuzz"] = {



    "alias": r"fizzbuzz|fizz_buzz|физзбазз",



    "tests": """



def test_{fn}():



    result = {fn}(15)



    assert result[2] == "Fizz"



    assert result[4] == "Buzz"



    assert result[14] == "FizzBuzz"



    assert len(result) == 15



""",



}







SPECS["longest_common_prefix"] = {



    "alias": r"longest_common_prefix|lcp|общ.*префикс",



    "tests": """



def test_{fn}():



    assert {fn}(["flower", "flow", "flight"]) == "fl"



    assert {fn}(["dog", "racecar", "car"]) == ""



    assert {fn}(["a"]) == "a"



""",



}







SPECS["is_balanced"] = {



    "alias": r"is_balanced|balanced_brackets|сбалансированн.*скобк",



    "tests": """



def test_{fn}():



    assert {fn}("()[]{}") is True



    assert {fn}("(]") is False



    assert {fn}("([{}])") is True



    assert {fn}("") is True



""",



}







SPECS["is_power_of_two"] = {



    "alias": r"is_power_of_two|степен.*двоек|power.*two",



    "tests": """



def test_{fn}():



    assert {fn}(1) is True



    assert {fn}(2) is True



    assert {fn}(3) is False



    assert {fn}(16) is True



    assert {fn}(0) is False



""",



}







SPECS["second_largest"] = {



    "alias": r"second_largest|второй.*максимум",



    "tests": """



def test_{fn}():



    assert {fn}([1, 5, 3, 4]) == 4



    assert {fn}([10, 10, 9]) == 9



    assert {fn}([1, 2]) == 1



""",



}







SPECS["chunk_list"] = {



    "alias": r"chunk_list|chunk|batch_list|разбиен.*чанк",



    "tests": """



def test_{fn}():



    assert {fn}([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]



    assert {fn}([], 2) == []



    assert {fn}([1, 2, 3], 1) == [[1], [2], [3]]



""",



}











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








class StrongTestGenerator:



    def generate(self, code, description=""):
        text = (description or "").lower()
        key = None
        for k, spec in SPECS.items():
            if re.search(spec["alias"], text):
                key = k
                break
        if key is None:
            return ""
        src = textwrap.dedent(code or '')
        names = re.findall(r"^(?:def|class)\s+(\w+)", src, re.M)
        if not names:
            names = re.findall(r"(?:def|class)\s+(\w+)", src)
        if not names:
            return ""
        fn = None
        if key in names:
            fn = key
        if fn is None:
            for n in names:
                if n.lower() in text:
                    fn = n
                    break
        if fn is None:
            fn = names[-1]
        return SPECS[key]["tests"].replace("{fn}", fn).strip()




# CPU-1 FIX: route is_anagram_palindrome before is_palindrome (was stolen)
def _cpu1_reorder_anagram_palindrome():
    if "is_anagram_palindrome" not in SPECS:
        return
    if "is_palindrome" not in SPECS:
        return
    _keys = list(SPECS.keys())
    if _keys.index("is_anagram_palindrome") < _keys.index("is_palindrome"):
        return
    _spec = SPECS.pop("is_anagram_palindrome")
    _ordered = {}
    for _k, _v in SPECS.items():
        if _k == "is_palindrome":
            _ordered["is_anagram_palindrome"] = _spec
        _ordered[_k] = _v
    SPECS.clear()
    SPECS.update(_ordered)


_cpu1_reorder_anagram_palindrome()
