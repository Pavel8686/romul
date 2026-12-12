"""V4.4.3: test_generator.py — +3 шаблона (merge_sort, Queue, memo_fib).
Идемпотентно. Бэкап: scripts/test_generator.py.bak.v443
"""
import shutil
from pathlib import Path

TG = Path("scripts/test_generator.py")
BAK = Path("scripts/test_generator.py.bak.v443")

# Anchor: закрывающая `]` после TEMPLATES
ANCHOR = '''    (r"def (?P<fn>validate_email\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("test@example.com") is True
    assert {fn}("bad-email") is False
"""),
]'''

NEW = '''    (r"def (?P<fn>validate_email\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}("test@example.com") is True
    assert {fn}("bad-email") is False
"""),
    # V4.4.3: merge_sort, Queue, memo_fib
    (r"def (?P<fn>merge_sort\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}([3, 1, 2]) == [1, 2, 3]
    assert {fn}([]) == []
    assert {fn}([1]) == [1]
    assert {fn}([5, 2, 8, 1, 9]) == [1, 2, 5, 8, 9]
"""),
    (r"class (?P<fn>Queue\\w*)\\b", """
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
    (r"def (?P<fn>fib\\w*)\\([^)]+\\)", """
def test_{fn}():
    assert {fn}(0) == 0
    assert {fn}(1) == 1
    assert {fn}(10) == 55
    assert {fn}(20) == 6765
"""),
]'''

def main():
    if not TG.exists():
        print(f"FAIL: {TG} не найден")
        return 1
    src = TG.read_text(encoding="utf-8")
    if "V4.4.3: merge_sort, Queue, memo_fib" in src:
        print("OK: V4.4.3 уже применён")
        return 0
    if ANCHOR not in src:
        print("FAIL: не нашёл 'validate_email' + ']' в TEMPLATES")
        print("Пришли: Get-Content .\\scripts\\test_generator.py | Select-Object -Skip 95 -First 15")
        return 2
    if not BAK.exists():
        shutil.copy2(TG, BAK)
        print(f"Бэкап: {BAK}")
    src = src.replace(ANCHOR, NEW, 1)
    TG.write_text(src, encoding="utf-8")
    print(f"OK: {TG} обновлён (+3 шаблона)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())