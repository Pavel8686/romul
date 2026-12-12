# -*- coding: utf-8 -*-
import re, sys, json, shutil, py_compile, importlib, hashlib
from pathlib import Path
from datetime import datetime
from collections import Counter

ROOT = Path(r"G:\Romul")
FE = ROOT / "scripts" / "evolution_engine.py"
FB = ROOT / "data" / "replay_buffer.jsonl"
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
BK = ROOT / "_backup_patch"; BK.mkdir(parents=True, exist_ok=True)
BKE = BK / ("evolution_engine_seed_" + TS + ".py")
BKB = BK / ("replay_buffer_" + TS + ".jsonl")
shutil.copy2(FE, BKE); shutil.copy2(FB, BKB)
print("backups:", BKE.name, "|", BKB.name)

gates = {}
s = FE.read_text(encoding="utf-8-sig")

# ---------- ФИКС 1: обрезка task ----------
OLD_T = '"task": task_text[:500],'
NEW_T = '"task": task_text[:4000],'
if OLD_T in s:
    s = s.replace(OLD_T, NEW_T); gates["truncation_raised"] = True
else:
    gates["truncation_raised"] = NEW_T in s
    print("note: truncation already raised or pattern differs")

# ---------- ФИКС 2: монотонный seq для seed ----------
NEW_BLOCK = '''        if category == "market":
            try:
                from scripts.market_oracle import MarketOracle
                mo = MarketOracle()
                kinds = list(mo.SPECS.keys())
                import json as _json
                from pathlib import Path as _Path
                _rot = _Path(__file__).resolve().parent.parent / "data" / "market_kind_rotation.json"
                _off, _seq = 0, 0
                try:
                    if _rot.exists():
                        _st = _json.loads(_rot.read_text(encoding="utf-8"))
                        _off = int(_st.get("offset", 0))
                        _seq = int(_st.get("seq", 0))
                except Exception:
                    _off, _seq = 0, 0
                _n = len(kinds)
                out, _used = [], []
                for i in range(size):
                    kind = kinds[(_off + i) % _n]
                    task = mo.generate_task(kind, seed=1000003 + _seq + i)
                    h = Hypothesis("market_%d" % i, "market", task["text"])
                    h.kind = kind
                    out.append(h)
                    _used.append(kind)
                try:
                    _rot.parent.mkdir(parents=True, exist_ok=True)
                    _rot.write_text(_json.dumps(
                        {"offset": (_off + size) % _n, "seq": _seq + size,
                         "last_kinds": _used}, ensure_ascii=False), encoding="utf-8")
                except Exception:
                    pass
                print("[EvolutionEngine] market seed kinds: %s (seq=%d)" % (", ".join(_used), _seq))
                return out
            except Exception as e:
                print(f"[EvolutionEngine] market seed error: {e}")
                return []
'''
pat = re.compile(r'        if category == "market":\n.*?(?=        elif category == "finance":)', re.DOTALL)
s, n = pat.subn(lambda m: NEW_BLOCK, s)
gates["seed_block_replaced"] = (n == 1)
FE.write_text(s, encoding="utf-8")
try:
    py_compile.compile(str(FE), doraise=True); gates["compile"] = True
except Exception as e:
    gates["compile"] = False; print("COMPILE FAIL:", e)

ROT = ROOT / "data" / "market_kind_rotation.json"
ROT.write_text(json.dumps({"offset": 0, "seq": 0, "last_kinds": []}, ensure_ascii=False), encoding="utf-8")

# ---------- ФИКС 3: чистка буфера ----------
def payload_ok(task):
    m = re.search(r"###ORACLE###\s*(\{.*)", task, re.DOTALL)
    if not m:
        return False
    try:
        p = json.loads(m.group(1).splitlines()[0])
        return "kind" in p and "answer" in p
    except Exception:
        return False

kept, dropped_dup, dropped_bad = [], 0, 0
seen_market = set()
before = Counter(); after = Counter()
with FB.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        line = line.rstrip("\n")
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except Exception:
            kept.append(line); continue
        cat = (r.get("category") or "").lower()
        before[cat] += 1
        if cat != "market":
            kept.append(line); after[cat] += 1; continue
        task = r.get("task", "")
        h = hashlib.sha256(task.encode("utf-8")).hexdigest()
        if h in seen_market:
            dropped_dup += 1; continue
        if not payload_ok(task):
            dropped_bad += 1; continue
        seen_market.add(h)
        kept.append(line); after[cat] += 1

FB.write_text("\n".join(kept) + "\n", encoding="utf-8")
print("\nчистка: дублей удалено %d, битых удалено %d" % (dropped_dup, dropped_bad))
print("по категориям до:", dict(before))
print("по категориям после:", dict(after))
gates["non_market_untouched"] = all(before[c] == after[c] for c in before if c != "market")
gates["dupes_removed"] = dropped_dup > 0

# ---------- ГЕЙТЫ: разнообразие и покрытие ----------
sys.path.insert(0, str(ROOT))
try:
    import scripts.evolution_engine as ee
    importlib.reload(ee)
    import scripts.market_oracle as mom
    expected = set(mom.MarketOracle().SPECS.keys())
    eng = ee.EvolutionEngine()

    texts, kinds_seen = [], Counter()
    for call in range(3):
        pop = eng._seed_population("market", 10)
        for h in pop:
            texts.append(h.text)
            kinds_seen[getattr(h, "kind", "?")] += 1
    gates["seeds_unique"] = len(set(texts)) == len(texts)
    gates["full_coverage"] = set(kinds_seen.keys()) == expected
    gates["payload_intact"] = all(payload_ok(t) for t in texts)
    print("\nзасевов 3x10: уникальных task %d из %d" % (len(set(texts)), len(texts)))
    print("покрытие:", dict(kinds_seen))

    # буфер после чистки
    rows = []
    with FB.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except Exception:
                continue
            if (r.get("category") or "").lower() == "market":
                rows.append(r)
    hs = Counter(hashlib.sha256(r.get("task","").encode("utf-8")).hexdigest() for r in rows)
    gates["buffer_no_dupes"] = all(c == 1 for c in hs.values())
    gates["buffer_all_valid"] = all(payload_ok(r.get("task","")) for r in rows)
    print("\nmarket в буфере после чистки:", len(rows))
    kc = Counter()
    for r in rows:
        m = re.search(r"###ORACLE###\s*(\{.*)", r.get("task",""), re.DOTALL)
        try:
            kc[json.loads(m.group(1).splitlines()[0])["kind"]] += 1
        except Exception:
            kc["?"] += 1
    print("виды:", dict(kc))
except Exception as e:
    gates["runtime"] = False
    print("RUNTIME FAIL:", type(e).__name__, e)
    import traceback; traceback.print_exc()

print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)

if not all(gates.values()):
    shutil.copy2(BKE, FE); shutil.copy2(BKB, FB)
    print("\nROLLBACK: движок и буфер восстановлены")
    sys.exit(1)

print("\nALL GATES PASSED")
