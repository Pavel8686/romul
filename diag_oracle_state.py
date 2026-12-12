# -*- coding: utf-8 -*-
import sys, importlib, json
from pathlib import Path
sys.path.insert(0, r"G:\Romul")

import scripts.market_oracle as mom
importlib.reload(mom)
mo = mom.MarketOracle()

print("=" * 72)
print("ТЕКУЩЕЕ СОСТОЯНИЕ MarketOracle.SPECS")
print("=" * 72)
print("kinds:", len(mo.SPECS))
for k in mo.SPECS:
    mode = mo.SPECS[k].get("mode", "function")
    print("   %-28s mode=%s" % (k, mode))

print("\n" + "=" * 72)
print("ЕСТЬ ЛИ ЧИСЛОВЫЕ ВИДЫ?")
print("=" * 72)
numeric = [k for k in mo.SPECS if k.startswith("calc_")]
if not numeric:
    print("  ❌ НЕТ — файл откачен после последнего smoke")
    print("  Нужен повторный patch_numeric_oracle.py")
else:
    print("  ✅ Есть:", numeric)

print("\n" + "=" * 72)
print("ПРОВЕРКА ЛОГА ПОСЛЕДНЕЙ НОЧИ")
print("=" * 72)
import re
logs = sorted(Path(r"G:\Romul\logs").glob("market_real_*.log"))
if logs:
    p = logs[-1]
    raw = p.read_bytes()
    txt = (raw.decode("utf-16", errors="replace")
           if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8", errors="replace"))
    seqs = re.findall(r"\(seq=(\d+)\)", txt)
    print("лог: %s" % p.name)
    print("seqs:", seqs)
    print("всего циклов:", len(seqs))
