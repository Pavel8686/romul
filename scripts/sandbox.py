"""V4.2.1: Sandbox - безопасный запуск Python-кода.
subprocess + таймаут 5 сек. Ограниченные builtins (без open/os/sys).
Возвращает dict: {ok, stdout, stderr, error, elapsed}.
"""
import subprocess
import sys
import tempfile
import time
from pathlib import Path


# Ограниченные builtins (безопасный минимум: без open, os, sys, import)
SAFE_BUILTINS = """
__builtins__ = {
    'print': print, 'len': len, 'range': range, 'str': str, 'int': int,
    'float': float, 'bool': bool, 'list': list, 'dict': dict, 'set': set,
    'tuple': tuple, 'sum': sum, 'min': min, 'max': max, 'abs': abs,
    'round': round, 'sorted': sorted, 'enumerate': enumerate, 'zip': zip,
    'map': map, 'filter': filter, 'any': any, 'all': all, 'reversed': reversed,
    'Exception': Exception, 'ValueError': ValueError, 'TypeError': TypeError,
    'IndexError': IndexError, 'KeyError': KeyError,
    'ZeroDivisionError': ZeroDivisionError,
    'True': True, 'False': False, 'None': None,
}
"""


def run(code: str, test_call: str = None, timeout: int = 5) -> dict:
    """Запускает код в sandbox.

    Параметры:
      code - Python-код (строка)
      test_call - опциональная строка-вызов (например, 'add(2, 3)'),
                   выполняется ПОСЛЕ кода
      timeout - таймаут, сек

    Возвращает:
      {"ok": bool, "stdout": str, "stderr": str, "error": str|None, "elapsed": float}
    """
    if not code or not code.strip():
        return {
            "ok": False, "stdout": "", "stderr": "",
            "error": "empty code", "elapsed": 0.0,
        }

    full_code = SAFE_BUILTINS + "\n" + code
    if test_call:
        full_code += f"\nprint({test_call})\n"

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(full_code)
        path = Path(f.name)

    t0 = time.time()
    try:
        proc = subprocess.run(
            [sys.executable, str(path)],
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
        elapsed = round(time.time() - t0, 2)
        ok = proc.returncode == 0
        return {
            "ok": ok,
            "stdout": (proc.stdout or "").strip(),
            "stderr": (proc.stderr or "").strip(),
            "error": None if ok else (proc.stderr or "").strip()[:300],
            "elapsed": elapsed,
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": False, "stdout": "", "stderr": "",
            "error": f"timeout ({timeout}s)", "elapsed": float(timeout),
        }
    except Exception as e:
        return {
            "ok": False, "stdout": "", "stderr": "",
            "error": f"{type(e).__name__}: {e}", "elapsed": round(time.time() - t0, 2),
        }
    finally:
        try:
            path.unlink(missing_ok=True)
        except Exception:
            pass


if __name__ == "__main__":
    print("=== Тест 1: add(2, 3) ===")
    r1 = run("def add(a, b):\n    return a + b\n", test_call="add(2, 3)")
    print(r1)

    print("\n=== Тест 2: import re (внутри sandbox НЕЛЬЗЯ) ===")
    r2 = run("import re\ndef validate_email(e):\n    return bool(re.match(r'^\\S+@\\S+$', e))\n",
             test_call='validate_email("test@example.com")')
    print(r2)

    print("\n=== Тест 3: NameError (re не импортирован) ===")
    r3 = run("def validate_email(e):\n    return bool(re.match(r'^\\S+@\\S+$', e))\n",
             test_call='validate_email("test@example.com")')
    print(r3)

    print("\n=== Тест 4: SyntaxError ===")
    r4 = run("def add(a, b):\n    return a + \n")
    print(r4)

