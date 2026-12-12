import json, urllib.request, ssl
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def get(u):
    r = urllib.request.Request(u, headers={"User-Agent":"romul-probe/1.0"})
    with urllib.request.urlopen(r, timeout=30, context=ctx) as f:
        return json.loads(f.read().decode("utf-8"))

T = [
 ("LKOH candles",
  "https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/LKOH/candles.json?from=2026-11-01&till=2026-11-28&interval=24&iss.meta=off"),
 ("LKOH dividends",
  "https://iss.moex.com/iss/securities/LKOH/dividends.json?iss.meta=off"),
 ("LKOH marketdata",
  "https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/LKOH.json?iss.meta=off&iss.only=marketdata"),
 ("OFZ board TQOB",
  "https://iss.moex.com/iss/engines/stock/markets/bonds/boards/TQOB/securities.json?iss.meta=off&iss.only=securities&securities.columns=SECID,SHORTNAME,PREVPRICE,MATDATE"),
]
out = {}
for name, url in T:
    try:
        d = get(url); blocks = list(d.keys())
        print("OK  ", name, "blocks:", blocks)
        for b in blocks:
            cols = d[b].get("columns", []); rows = d[b].get("data", [])
            print("      ", b, "rows:", len(rows), "cols:", cols[:8])
            if rows: print("       last:", rows[-1][:8])
        out[name] = d
    except Exception as e:
        print("FAIL", name, type(e).__name__, str(e)[:120])

from pathlib import Path
p = Path(r"G:\Romul\data\market_probe.json")
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("SAVED", p)
