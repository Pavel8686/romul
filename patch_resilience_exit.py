# -*- coding: utf-8 -*-
import sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

F = Path(r"G:\Romul\scripts\bond_analytics.py")
BK = Path(r"G:\Romul\_backup_patch") / ("bond_analytics_resil_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("backup:", BK.name)

s = F.read_text(encoding="utf-8-sig")
gates = {}

# ---------- 1. import time ----------
if "import time" not in s:
    s = s.replace("import json\nimport ssl", "import json\nimport ssl\nimport time", 1)
gates["import_time"] = "import time" in s

# ---------- 2. _get: retry + timeout 30 + кэш ----------
OLD_GET = '''def _get(url, timeout=15):
    if not any(h in url for h in WHITELIST):
        raise ValueError("host not in whitelist: " + url)
    req = urllib.request.Request(url, headers=_UA)
    with urllib.request.urlopen(req, timeout=timeout, context=_CTX) as r:
        return json.loads(r.read().decode("utf-8"))'''

NEW_GET = '''_CACHE = {}
_CACHE_TTL = 60.0


def _get(url, timeout=30, retries=3):
    """HTTP с повторами и кэшем TTL. MOEX иногда отвечает медленно."""
    if not any(h in url for h in WHITELIST):
        raise ValueError("host not in whitelist: " + url)
    now = time.time()
    hit = _CACHE.get(url)
    if hit and (now - hit[0]) < _CACHE_TTL:
        return hit[1]
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=_UA)
            with urllib.request.urlopen(req, timeout=timeout, context=_CTX) as r:
                data = json.loads(r.read().decode("utf-8"))
            _CACHE[url] = (time.time(), data)
            return data
        except Exception as e:
            last = e
            if attempt < retries - 1:
                time.sleep(1.5 * (attempt + 1))
    raise last'''

if OLD_GET in s:
    s = s.replace(OLD_GET, NEW_GET); gates["retry_patched"] = True
else:
    gates["retry_patched"] = "_CACHE_TTL" in s
    print("note: _get already patched or signature differs")

# ---------- 3. пометка к простой годовой при коротком сроке ----------
OLD_ANN = '''          "  Простая годовая (без реинвеста): " + _fmt(a["ann_simple"], "%"),'''
NEW_ANN = '''          "  Простая годовая (без реинвеста): " + _fmt(a["ann_simple"], "%")
          + ("  <-- экстраполяция короткого срока, не ориентир" if a["days"] <= 90 else ""),'''
if OLD_ANN in s:
    s = s.replace(OLD_ANN, NEW_ANN); gates["ann_caveat"] = True
else:
    gates["ann_caveat"] = "экстраполяция короткого срока" in s

# ---------- 4. секция ТОЧКА ВЫХОДА ----------
ANCHOR = '''    if a["warn"]:
        L += ["", "ПРЕДУПРЕЖДЕНИЯ"]'''

EXIT_BLOCK = '''    _ex = [e for e in a["entry"] if e["max_price_pct"] is not None]
    if _ex:
        _lo = min(_ex, key=lambda e: e["target_net_pct"])
        L += ["",
              "ТОЧКА ВЫХОДА (уровень фиксации прибыли, не прогноз цены)",
              "  При цене >= " + _fmt(_lo["max_price_pct"], "%")
              + " (" + _fmt(_lo["max_dirty"], " руб.") + " с НКД) net-доходность падает до "
              + _fmt(_lo["target_net_pct"], "%") + " и ниже.",
              "  Смысл: премия за риск исчерпана, дальше бумага не оплачивает риск."]
        if a["distress"]:
            L.append("  При дистрессе выход определяется новостями эмитента, а не ценовым уровнем.")

    if a["warn"]:
        L += ["", "ПРЕДУПРЕЖДЕНИЯ"]'''

if ANCHOR in s:
    s = s.replace(ANCHOR, EXIT_BLOCK, 1); gates["exit_section"] = True
else:
    gates["exit_section"] = "ТОЧКА ВЫХОДА" in s
    print("note: anchor not found or already patched")

F.write_text(s, encoding="utf-8")
try:
    py_compile.compile(str(F), doraise=True); gates["compile"] = True
except Exception as e:
    gates["compile"] = False; print("COMPILE FAIL:", e)

# ---------- живые гейты: все три бумаги без таймаута ----------
sys.path.insert(0, r"G:\Romul")
try:
    import importlib, time as _t
    import scripts.bond_analytics as ba
    importlib.reload(ba)

    ISINS = ["RU000A10B9Q9", "RU000A107RZ0", "RU000A107G22"]
    t0 = _t.time()
    reps = {}
    for i in ISINS:
        a = ba.analyze(i)
        gates["ok_" + i] = a.get("ok") is True
        if a.get("ok"):
            reps[i] = ba.format_report(a)
            prices = [e["max_price_pct"] for e in a["entry"] if e["max_price_pct"] is not None]
            gates["entry_" + i] = len(prices) == len(a["entry"])
            gates["mono_" + i] = all(prices[k] > prices[k+1] for k in range(len(prices)-1))
    elapsed = _t.time() - t0

    gates["all_three_reports"] = len(reps) == 3
    gates["exit_in_report"] = all("ТОЧКА ВЫХОДА" in r for r in reps.values())
    gates["distress_marked"] = "УСЛОВНО" in reps.get("RU000A107RZ0", "")
    gates["corpsan_recovered"] = "КОРПСАН" in reps.get("RU000A107G22", "")

    # кэш: второй прогон должен быть заметно быстрее
    t1 = _t.time()
    for i in ISINS:
        ba.analyze(i)
    elapsed2 = _t.time() - t1
    gates["cache_works"] = elapsed2 < elapsed
    print("first pass: %.1fs | cached pass: %.2fs" % (elapsed, elapsed2))
except Exception as e:
    gates["runtime"] = False
    print("RUNTIME FAIL:", type(e).__name__, e)
    import traceback; traceback.print_exc()

print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)

if not all(gates.values()):
    shutil.copy2(BK, F)
    print("\nROLLBACK: восстановлен бэкап")
    sys.exit(1)

print("\nALL GATES PASSED")
print("\n" + reps["RU000A107G22"])
