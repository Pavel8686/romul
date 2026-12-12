"""V4.4.2: прямой тест pytest на сгенерированном коде + тестах."""
import sys, subprocess, tempfile
sys.path.insert(0, "scripts")
from pathlib import Path
from test_generator import TestGenerator

code = "def add_numbers(x, y):\n    return x + y\n"
tests = TestGenerator(".").generate(code, "сложение")
print(f"tests:\n{tests}\n")

with tempfile.TemporaryDirectory() as td:
    p = Path(td)
    (p / "test_code.py").write_text(code + "\n\n" + tests, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(p), "-v", "--tb=short"],
        capture_output=True, text=True, timeout=30,
    )
    print(f"returncode: {proc.returncode}")
    print(f"stdout:\n{proc.stdout}")
    print(f"stderr:\n{proc.stderr}")