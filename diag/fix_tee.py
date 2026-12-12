from pathlib import Path
ROOT = Path(r"G:\Romul")
cands = [ROOT / "_tee.py", ROOT / "scripts" / "_tee.py", ROOT / "diag" / "_tee.py"]
p = None
for c in cands:
    if c.exists():
        p = c
        break
if p is None:
    print("ERROR: _tee.py not found")
    raise SystemExit(2)
print("found:", p)
bak = p.with_suffix(".py.bak")
if not bak.exists():
    bak.write_bytes(p.read_bytes())
    print("backup:", bak)
NEW = [
 "import atexit",
 "import os",
 "import sys",
 "",
 "",
 "class _T:",
 "    def __init__(self, stream, fh):",
 "        self._stream = stream",
 "        self._fh = fh",
 "",
 "    def write(self, s):",
 "        try:",
 "            self._stream.write(s)",
 "        except Exception:",
 "            pass",
 "        try:",
 "            self._fh.write(s)",
 "        except Exception:",
 "            pass",
 "",
 "    def flush(self):",
 "        try:",
 "            self._stream.flush()",
 "        except Exception:",
 "            pass",
 "        try:",
 "            self._fh.flush()",
 "        except Exception:",
 "            pass",
 "",
 "    def isatty(self):",
 "        try:",
 "            return bool(self._stream.isatty())",
 "        except Exception:",
 "            return False",
 "",
 "    def __getattr__(self, name):",
 "        return getattr(self._stream, name)",
 "",
 "",
 "def _out_path():",
 "    argv0 = sys.argv[0] if (sys.argv and sys.argv[0]) else \"unknown.py\"",
 "    d = os.path.dirname(os.path.abspath(argv0))",
 "    stem = os.path.splitext(os.path.basename(argv0))[0]",
 "    outd = os.path.join(d, \"out\")",
 "    try:",
 "        os.makedirs(outd, exist_ok=True)",
 "    except Exception:",
 "        outd = d",
 "    return os.path.join(outd, stem + \".txt\")",
 "",
 "",
 "_p = _out_path()",
 "try:",
 "    _fh = open(_p, \"w\", encoding=\"utf-8\", errors=\"replace\")",
 "    sys.stdout = _T(sys.stdout, _fh)",
 "    sys.stderr = _T(sys.stderr, _fh)",
 "",
 "    def _close():",
 "        try:",
 "            _fh.flush()",
 "            _fh.close()",
 "        except Exception:",
 "            pass",
 "",
 "    atexit.register(_close)",
 "    print(\"[tee] output ->\", _p)",
 "except Exception:",
 "    pass",
]
text = "\n".join(NEW) + "\n"
compile(text, str(p), "exec")
p.write_text(text, encoding="utf-8")
print("rewritten, compile OK")
