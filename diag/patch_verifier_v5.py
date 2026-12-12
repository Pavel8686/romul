"""Патч generator_verifier.py: настоящий pytest + fail-closed."""
from pathlib import Path

src = Path(r"G:\Romul\scripts\generator_verifier.py")
txt = src.read_text(encoding="utf-8")
original = txt
n_changes = 0

# ---- FIX 1: sandbox_run -> настоящий pytest (subprocess + tempfile) ----
OLD_1 = """    try:
        combined = code + "\\n\\n" + test_code
        result = sandbox_run(combined, timeout=15)
        if result.get("ok"):
            return {"pass": True, "reason": "pytest passed"}
        err = (result.get("stderr") or result.get("error") or "")[:300]
        return {"pass": False, "reason": f"pytest failed: {err}"}
    except Exception as e:
        return {"pass": True, "reason": f"pytest не запустился: {e}"}"""

NEW_1 = """    import subprocess, tempfile as _tf, os as _os
    try:
        with _tf.TemporaryDirectory() as _td:
            _p = _os.path.join(_td, "test_code.py")
            with open(_p, "w", encoding="utf-8") as _f:
                _f.write(code + "\\n\\n" + test_code)
            _r = subprocess.run(
                [sys.executable, "-m", "pytest", _p, "--tb=short", "-q",
                 "-p", "no:cacheprovider"],
                capture_output=True, text=True, timeout=60,
                encoding="utf-8", errors="replace",
            )
            _out = (_r.stdout or "") + "\\n" + (_r.stderr or "")
            if _r.returncode == 0:
                return {"pass": True, "reason": "pytest passed"}
            return {"pass": False, "reason": f"pytest failed:\\n{_out[-600:]}"}
    except subprocess.TimeoutExpired:
        return {"pass": False, "reason": "pytest timeout (60s)"}
    except Exception as e:
        return {"pass": False, "reason": f"pytest error: {e}"}"""

if OLD_1 in txt:
    txt = txt.replace(OLD_1, NEW_1, 1)
    n_changes += 1
    print("FIX 1 applied: sandbox_run -> real pytest")
else:
    print("FIX 1 SKIPPED: OLD_1 not found (file damaged? manual edit?)")

# ---- FIX 2: TestGenerator error -> fail-closed ----
OLD_2 = '''    except Exception as e:
        print(f"[pytest] TestGenerator error: {e}")
        return {"pass": True, "reason": f"тест-генератор: {e}"}'''
NEW_2 = '''    except Exception as e:
        print(f"[pytest] TestGenerator error: {e}")
        return {"pass": False, "reason": f"тест-генератор: {e}"}'''
if OLD_2 in txt:
    txt = txt.replace(OLD_2, NEW_2, 1)
    n_changes += 1
    print("FIX 2 applied: TestGenerator error -> fail-closed")
else:
    print("FIX 2 SKIPPED: OLD_2 not found")

# ---- FIX 3: no tests generated -> fail-closed ----
OLD_3 = '''    if not test_code or "def test_" not in test_code:
        return {"pass": True, "reason": "тесты не сгенерированы"}'''
NEW_3 = '''    if not test_code or "def test_" not in test_code:
        return {"pass": False, "reason": "тесты не сгенерированы"}'''
if OLD_3 in txt:
    txt = txt.replace(OLD_3, NEW_3, 1)
    n_changes += 1
    print("FIX 3 applied: no tests -> fail-closed")
else:
    print("FIX 3 SKIPPED: OLD_3 not found")

# ---- FIX 4: code tools unavailable -> fail-closed ----
OLD_4 = '''    if not _HAS_CODE_TOOLS:
        return {"pass": True, "reason": "code tools недоступны"}'''
NEW_4 = '''    if not _HAS_CODE_TOOLS:
        return {"pass": False, "reason": "code tools недоступны"}'''
if OLD_4 in txt:
    txt = txt.replace(OLD_4, NEW_4, 1)
    n_changes += 1
    print("FIX 4 applied: code tools unavailable -> fail-closed")
else:
    print("FIX 4 SKIPPED: OLD_4 not found")

print(f"\nИТОГО применено фиксов: {n_changes}/4")

if n_changes == 0:
    print("НИ ОДИН ФИКС НЕ ПРИМЕНИЛСЯ. Файл повреждён (IndentationError из D3).")
    print("Восстановим из бэкапа:")
    import shutil
    bak = Path(r"G:\Romul\scripts\generator_verifier.py.bak.d3")
    if bak.exists():
        shutil.copy(bak, src)
        print(f"  восстановлено из {bak}")
        print("Запусти этот скрипт ещё раз.")
    else:
        print("  бэкап не найден — требуется ручное вмешательство")
    raise SystemExit(2)

src.write_text(txt, encoding="utf-8")
print(f"\nфайл записан: {src} ({src.stat().st_size} байт)")
