"""Исправить count_words построчно."""
from pathlib import Path

stg = Path(r"G:\Romul\scripts\strong_test_generator.py")
lines = stg.read_bytes().decode("utf-8-sig").splitlines()

hit = False
for i, ln in enumerate(lines):
    if '"  spaces  ") == 2' in ln:
        lines[i] = ln.replace('== 2', '== 1')
        hit = True
        print("line %d: %s -> %s" % (i + 1, ln.strip(), lines[i].strip()))
        break

if hit:
    text = "\n".join(lines) + "\n"
    compile(text, str(stg), "exec")
    stg.write_text(text, encoding="utf-8")
    print("compile OK, size:", stg.stat().st_size)
else:
    print("NOT FOUND: '  spaces  ') == 2'")

sys.path.insert(0, str(Path(r"G:\Romul")))
from scripts.strong_test_generator import SPECS
from scripts.sandbox_docker import run_in_docker

print("\n=== Контроль после фикса ===")
good = "def count_words(s):\n    return len(s.split())\n"
tests = SPECS["count_words"]["tests"].replace("{fn}", "count_words")
r = run_in_docker(good, tests, timeout=60)
print("correct count_words -> ok=%s" % r["ok"])
if not r["ok"]:
    print((r.get("stdout") or "")[-500:])
