import sys
from pathlib import Path
sys.path.insert(0, str(Path(r"G:\Romul\deploy_h100")))
sys.path.insert(0, str(Path(r"G:\Romul\deploy_h100\scripts")))
import importlib.util
spec = importlib.util.spec_from_file_location(
    "es", r"G:\Romul\deploy_h100\eval_student.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print("executed without loading model:", not hasattr(mod, "model"))
print("=== T1 correct code (expect ok=True) ===")
r1 = mod.run_local("def add(a, b):\n    return a + b\n",
                   "def test_add():\n    assert add(2, 3) == 5\n", timeout=30)
print("ok=%s" % r1["ok"], "| stdout:", r1["stdout"][:80].replace("\n", " "))
print("=== T2 wrong code (expect ok=False) ===")
r2 = mod.run_local("def add(a, b):\n    return a - b\n",
                   "def test_add():\n    assert add(2, 3) == 5\n", timeout=30)
print("ok=%s" % r2["ok"], "| error:", (r2["error"] or "")[:80])
print("=== T3 infinite loop (expect ok=False timeout) ===")
r3 = mod.run_local("def add(a, b):\n    return a + b\n",
                   "def test_add():\n    while True:\n        pass\n", timeout=5)
print("ok=%s" % r3["ok"], "| error:", (r3["error"] or "")[:60])
ok = r1["ok"] and not r2["ok"] and not r3["ok"]
print("")
print("LOCAL RUNNER:", "PASS" if ok else "FAIL")
