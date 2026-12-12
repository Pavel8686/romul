import sys
from pathlib import Path
F = Path(r"G:\Romul\scripts\inbox_watcher.py")
src = F.read_text(encoding="utf-8-sig")

OLD = '"""V4.13i:'
NEW = 'r"""V4.13i:'
c = src.count(OLD)
print("occurrences:", c)
if c != 1:
    print("FAIL: expected 1, got", c, "- NOT modified"); sys.exit(1)

src = src.replace(OLD, NEW)
F.write_text(src, encoding="utf-8")

import py_compile
py_compile.compile(str(F), doraise=True)
print("OK: docstring fixed, compiles clean")
