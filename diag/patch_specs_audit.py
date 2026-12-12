"""Исправить count_words + аудит всех 40 спеков на противоречия."""
from pathlib import Path
import sys
import inspect

stg = Path(r"G:\Romul\scripts\strong_test_generator.py")
t = stg.read_bytes().decode("utf-8-sig")

# --- 1. Исправить count_words ---
old = '''SPECS["count_words"] = {
    "alias": r"count_words|word_count|количеств.*слов|подсчёт.*слов",
    "tests": """
def test_{fn}():
    assert {fn}("hello world") == 2
    assert {fn}("") == 0
    assert {fn}("one two three four") == 4
    assert {fn}("  spaces  ") == 2
""",
}'''
new = '''SPECS["count_words"] = {
    "alias": r"count_words|word_count|количеств.*слов|подсчёт.*слов",
    "tests": """
def test_{fn}():
    assert {fn}("hello world") == 2
    assert {fn}("") == 0
    assert {fn}("one two three four") == 4
    assert {fn}("  spaces  ") == 1
""",
}'''
if old in t:
    t = t.replace(old, new, 1)
    print("count_words spec fixed")
else:
    print("count_words: pattern absent (already fixed?)")

compile(t, str(stg), "exec")
stg.write_text(t, encoding="utf-8")
print("compile OK, size:", stg.stat().st_size)

sys.path.insert(0, r"G:\Romul")
from scripts.strong_test_generator import SPECS, TASKS
from scripts.sandbox_docker import run_in_docker

print("\n=== D18: аудит всех 40 спеков ===")
bad = []
for k, spec in SPECS.items():
    if k not in TASKS:
        continue
    desc = TASKS[k]
    code_stub = ("class %s:\n    pass" % k) if k[0].isupper() else ("def %s(*args, **kwargs):\n    pass" % k)
    tests = spec["tests"].replace("{fn}", k)
    try:
        compile(code_stub + "\n\n" + tests, "<test>", "exec")
    except SyntaxError as e:
        bad.append((k, "syntax", str(e)))
        continue
    # Не запускаем Docker для скорости — только синтаксис
print("syntax errors:", len(bad))
for k, why, msg in bad:
    print("  %s: %s %s" % (k, why, msg[:80]))

print("\n=== Контроль: count_words теперь проходит ===")
good = "def count_words(s):\n    return len(s.split())\n"
tests = SPECS["count_words"]["tests"].replace("{fn}", "count_words")
r = run_in_docker(good, tests, timeout=60)
print("correct count_words -> ok=%s" % r["ok"])
if not r["ok"]:
    print((r.get("stdout") or "")[-500:])

print("\nPATCH SPECS DONE")
