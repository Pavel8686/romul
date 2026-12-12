import json, urllib.request, ssl
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
CAND=[
 "https://iss.moex.com/iss/securities/LKOH/dividends.json?iss.meta=off&iss.only=dividends",
 "https://iss.moex.com/iss/statistics/engines/stock/markets/shares/securities/LKOH/dividends.json?iss.meta=off",
 "https://iss.moex.com/iss/engines/stock/markets/shares/securities/LKOH/dividends.json?iss.meta=off",
 "https://iss.moex.com/iss/securities/LKOH.json?iss.meta=off&iss.only=description",
]
for u in CAND:
    try:
        r=urllib.request.Request(u, headers={"User-Agent":"romul-probe/1.0"})
        with urllib.request.urlopen(r, timeout=25, context=ctx) as f:
            d=json.loads(f.read().decode("utf-8"))
        blocks=list(d.keys())
        hit="dividends" in blocks
        print(("HIT " if hit else "miss"), blocks, u[:95])
        if hit:
            b=d["dividends"]; print("   cols:", b.get("columns")); print("   rows:", len(b.get("data",[])))
            for row in b.get("data",[])[-3:]: print("   ", row)
    except Exception as e:
        print("FAIL", type(e).__name__, str(e)[:80], u[:95])
