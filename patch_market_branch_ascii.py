import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
F = ROOT / "scripts" / "evolution_engine.py"
BK = ROOT / "_backup_patch" / ("mktbranch_ascii_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
BK.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK / F.name)
print("BACKUP ->", BK)

src = F.read_text(encoding="utf-8-sig")

NEW = '''        # === MARKET BRANCH ===
        if h.category == "market":
            try:
                from scripts.market_oracle import MarketOracle
                _mo = MarketOracle()
                _task = _mo.parse_task(h.text)
                if _task is None:
                    return 0.0, "MARKET: no oracle payload"
                _kind = _task.get("kind")
                _spec = _mo.SPECS.get(_kind)
                if not _spec:
                    return 0.0, "MARKET: unknown kind=%s" % _kind
                _prompt = (_spec["question"] + "\\n"
                           + "Return ONLY the Python function source. No markdown, no explanation.\\n")
                _code = self._llm(_prompt, temperature=0.2)
                if not _code:
                    return 0.0, "MARKET: empty LLM response"
                _code = _code.strip()
                if _code.startswith("```"):
                    _code = _code.split("\\n", 1)[1] if "\\n" in _code else ""
                    if "```" in _code:
                        _code = _code.rsplit("```", 1)[0]
                if "def " not in _code:
                    return 0.0, "MARKET: no function in response"
                h.code = _code
                h.answer = _code
                _test = _mo.make_test_code(_kind, _task)
                from scripts.sandbox_docker import run_in_docker
                _r = run_in_docker(_code, _test, timeout=60)
                if _r.get("ok"):
                    return 1.0, "MARKET: tests passed kind=%s" % _kind
                _err = (_r.get("stderr") or _r.get("stdout") or "")[:300]
                return 0.0, "MARKET: tests failed: %s" % _err
            except Exception as _e:
                return 0.0, "MARKET error: %s: %s" % (type(_e).__name__, _e)

'''

start = src.find("        # === MARKET BRANCH ===")
if start < 0:
    start = src.find('        if h.category == "market":')
if start < 0:
    print("FAIL: market branch not found"); sys.exit(1)

end = src.find("        task = mo.parse_task(h.text)", start)
if end < 0:
    print("FAIL: end anchor not found"); sys.exit(1)

src = src[:start] + NEW + src[end:]
F.write_text(src, encoding="utf-8")
py_compile.compile(str(F), doraise=True)
print("PATCHED market branch with ASCII prompts, compiles OK")
