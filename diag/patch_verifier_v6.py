"""Патч generator_verifier.py: подключаем StrongTestGenerator (гибрид)."""
from pathlib import Path

src = Path(r"G:\Romul\scripts\generator_verifier.py")
txt = src.read_text(encoding="utf-8")
n = 0

OLD_IMPORT = """try:
    from scripts.test_generator import TestGenerator
    _HAS_CODE_TOOLS = True
except Exception:
    _HAS_CODE_TOOLS = False"""

NEW_IMPORT = """try:
    from scripts.test_generator import TestGenerator
    _HAS_CODE_TOOLS = True
except Exception:
    _HAS_CODE_TOOLS = False
try:
    from scripts.strong_test_generator import StrongTestGenerator
    _HAS_STRONG = True
except Exception:
    StrongTestGenerator = None
    _HAS_STRONG = False"""

if OLD_IMPORT in txt:
    txt = txt.replace(OLD_IMPORT, NEW_IMPORT, 1)
    n += 1
    print("FIX 1 applied: import StrongTestGenerator")
else:
    print("FIX 1 SKIPPED: import block not found")

OLD_GEN = """        try:
            tg = TestGenerator()
            test_code = tg.generate(code, question or "")
            n_tests = test_code.count("def test_") if test_code else 0
            print(f"[pytest] тестов сгенерировано: {n_tests}")
        except Exception as e:
            print(f"[pytest] TestGenerator error: {e}")
            return {"pass": False, "reason": f"тест-генератор: {e}"}"""

NEW_GEN = """        try:
            test_code = ""
            oracle_kind = "none"
            if _HAS_STRONG:
                try:
                    tg_strong = StrongTestGenerator()
                    test_code = tg_strong.generate(code, question or "")
                    if test_code:
                        oracle_kind = "strong"
                except Exception:
                    test_code = ""
            if not test_code:
                tg_weak = TestGenerator()
                test_code = tg_weak.generate(code, question or "")
                if test_code:
                    oracle_kind = "weak"
            n_tests = test_code.count("def test_") if test_code else 0
            print(f"[pytest] oracle={oracle_kind} тестов={n_tests}")
        except Exception as e:
            print(f"[pytest] TestGenerator error: {e}")
            return {"pass": False, "reason": f"тест-генератор: {e}"}"""

if OLD_GEN in txt:
    txt = txt.replace(OLD_GEN, NEW_GEN, 1)
    n += 1
    print("FIX 2 applied: hybrid strong/weak oracle in _verify_code")
else:
    print("FIX 2 SKIPPED: gen block not found")

print(f"ИТОГО применено фиксов: {n}/2")
if n == 0:
    raise SystemExit(2)
src.write_text(txt, encoding="utf-8")
print(f"файл записан: {src} ({src.stat().st_size} байт)")
