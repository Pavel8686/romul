import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

ROOT = Path(r"G:\Romul")
BK = ROOT / "_backup_patch" / ("market_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
BK.mkdir(parents=True, exist_ok=True)

F = ROOT / "scripts" / "evolution_engine.py"
shutil.copy2(F, BK / F.name)
print("BACKUP ->", BK)

# 1. Import MarketOracle ? ?????? fitness_market
IMPORT_OLD = "        try:\n            from scripts.macro_oracle import MacroOracle\n        except Exception as e:"
IMPORT_NEW = """        try:
            from scripts.macro_oracle import MacroOracle
            from scripts.market_oracle import MarketOracle
        except Exception as e:"""

# 2. ???????? ????? market ????? finance
MARKET_BRANCH = """
        # === MARKET BRANCH ===
        if h.category == "market":
            try:
                mo = MarketOracle()
                task = mo.parse_task(h.text)
                if task is None:
                    return 0.0, "MARKET: ??? payload ###ORACLE###"
                kind = task.get("kind")
                if kind not in mo.SPECS:
                    return 0.0, f"MARKET: ??????????? kind={kind}"
                # ?????????? ??? ????? LLM
                prompt = ("?? ? ?????????? ???????????. " + task.get("question", "") + " "
                          + "????? ? ?????? ??? ??????? ?? Python, ??? markdown.")
                code = self._llm(prompt, temperature=0.3)
                if not code or "def " not in code:
                    return 0.0, "MARKET: ??? ????????? ????"
                h.code = code
                h.answer = code
                # ??????????? ????? Docker pytest
                test_code = mo.make_test_code(kind, task)
                from scripts.sandbox_docker import run_in_docker
                r = run_in_docker(code, test_code, timeout=60)
                if r["ok"]:
                    return 1.0, f"MARKET: ??? ?????? ????? ??? {kind}"
                else:
                    err = (r.get("stderr") or r.get("stdout") or "")[:300]
                    return 0.0, f"MARKET: ????? ?????: {err}"
            except Exception as e:
                return 0.0, f"MARKET error: {e}"
"""

# ????????? ????? ????? "task = mo.parse_task(h.text)"
BEFORE_PARSE = "        task = mo.parse_task(h.text)\n\n        if task is None:"
AFTER_PARSE = MARKET_BRANCH + "\n        task = mo.parse_task(h.text)\n\n        if task is None:"

src = F.read_text(encoding="utf-8-sig")
src = src.replace(IMPORT_OLD, IMPORT_NEW, 1)
src = src.replace(BEFORE_PARSE, AFTER_PARSE, 1)
F.write_text(src, encoding="utf-8")

py_compile.compile(str(F), doraise=True)
print("PATCHED evolution_engine.py ? MarketOracle integrated")

# 3. ???????? seed ??? market ? _seed_population
SEED_OLD = "        if category == \"finance\":"
SEED_NEW = """        if category == "market":
            try:
                from scripts.market_oracle import MarketOracle
                mo = MarketOracle()
                kinds = list(mo.SPECS.keys())
                out = []
                for i, kind in enumerate(kinds * (size // len(kinds) + 1))[:size]:
                    task = mo.generate_task(kind, seed=10000 + i)
                    h = Hypothesis("market_%d" % i, "market", task["text"])
                    h.kind = kind
                    out.append(h)
                return out
            except Exception as e:
                print(f"[EvolutionEngine] market seed error: {e}")
                return []
        elif category == "finance":"""

src2 = F.read_text(encoding="utf-8-sig")
if SEED_OLD in src2:
    src2 = src2.replace(SEED_OLD, SEED_NEW, 1)
    F.write_text(src2, encoding="utf-8")
    py_compile.compile(str(F), doraise=True)
    print("PATCHED _seed_population ? market seed added")
else:
    print("SKIP _seed_population ? pattern not found")

sys.path.insert(0, str(ROOT))
from scripts.evolution_engine import EvolutionEngine
e = EvolutionEngine()
seeds = e._seed_population("market", 8)
print("MARKET SEEDS:", len(seeds), [h.category for h in seeds[:3]])
print("DONE")
