"""MOEX data layer. Whitelist hosts, disk cache, provenance."""
import json, ssl, math, time, hashlib, urllib.request, urllib.parse
from pathlib import Path
from datetime import date, timedelta

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "market_cache"
CACHE.mkdir(parents=True, exist_ok=True)
ALLOW = ("iss.moex.com", "cbr.ru", "www.cbr.ru")
_CTX = ssl.create_default_context(); _CTX.check_hostname=False; _CTX.verify_mode=ssl.CERT_NONE

def fetch(url, ttl=3600):
    host = urllib.parse.urlsplit(url).hostname or ""
    if host not in ALLOW:
        raise ValueError("host not in whitelist: " + host)
    f = CACHE / (hashlib.sha256(url.encode("utf-8")).hexdigest()[:20] + ".json")
    if f.exists() and (time.time() - f.stat().st_mtime) < ttl:
        rec = json.loads(f.read_text(encoding="utf-8")); rec["cached"]=True; return rec
    req = urllib.request.Request(url, headers={"User-Agent":"romul-market/1.0"})
    with urllib.request.urlopen(req, timeout=30, context=_CTX) as r:
        data = json.loads(r.read().decode("utf-8"))
    rec = {"url":url, "fetched":time.time(), "data":data, "cached":False}
    f.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return rec

def _rows(rec, block):
    b = rec["data"].get(block) or {}
    cols = b.get("columns", [])
    return [dict(zip(cols, row)) for row in b.get("data", [])]

def candles(secid, days=365, board="TQBR", market="shares", engine="stock"):
    till = date.today(); frm = till - timedelta(days=days)
    base = ("https://iss.moex.com/iss/engines/%s/markets/%s/boards/%s/securities/%s/candles.json"
            "?from=%s&till=%s&interval=24&iss.meta=off" % (engine,market,board,secid,frm,till))
    out=[]; start=0
    for _ in range(20):
        rows = _rows(fetch(base + "&start=%d" % start), "candles")
        if not rows: break
        out.extend(rows); start += len(rows)
    return out

def stats(closes):
    n=len(closes)
    if n<2: return {"n":n}
    rets=[closes[i]/closes[i-1]-1.0 for i in range(1,n)]
    m=sum(rets)/len(rets)
    var=sum((r-m)**2 for r in rets)/(len(rets)-1) if len(rets)>1 else 0.0
    sd=math.sqrt(var); peak=closes[0]; mdd=0.0
    for c in closes:
        if c>peak: peak=c
        dd=(peak-c)/peak if peak else 0.0
        if dd>mdd: mdd=dd
    return {"n":n,"first":closes[0],"last":closes[-1],
            "total_return":closes[-1]/closes[0]-1.0,
            "mean_daily":m,"sigma_daily":sd,"sigma_annual":sd*math.sqrt(252.0),
            "max_drawdown":mdd}

def snapshot(secid="LKOH", days=365):
    cs=candles(secid, days=days)
    closes=[float(r["close"]) for r in cs if r.get("close") is not None]
    st=stats(closes); st["secid"]=secid; st["source"]="iss.moex.com"
    if cs:
        d0=cs[0]["begin"][:10]; d1=cs[-1]["begin"][:10]
        y=(date.fromisoformat(d1)-date.fromisoformat(d0)).days/365.25
        st["from"]=d0; st["to"]=d1; st["years"]=round(y,4)
        if y>0 and closes: st["cagr"]=(closes[-1]/closes[0])**(1.0/y)-1.0
    return st

def bond(secid, board="TQOB"):
    url=("https://iss.moex.com/iss/engines/stock/markets/bonds/boards/%s/securities/%s.json?iss.meta=off"
         % (board, secid))
    rec=fetch(url); sec=_rows(rec,"securities"); md=_rows(rec,"marketdata")
    s=sec[0] if sec else {}; m=md[0] if md else {}
    keep=("SECID","SHORTNAME","FACEVALUE","COUPONPERCENT","COUPONVALUE","NEXTCOUPON",
          "ACCRUEDINT","PREVPRICE","MATDATE","COUPONPERIOD")
    out={k:s.get(k) for k in keep if k in s}
    for k in ("YIELD","LAST","DURATION","BID","OFFER"):
        if k in m: out[k]=m[k]
    out["source"]="iss.moex.com"
    return out

if __name__ == "__main__":
    snap=snapshot("LKOH", days=365)
    print("=== LKOH 1Y ==="); print(json.dumps(snap, ensure_ascii=False, indent=1))
    b=bond("SU52005RMFS4")
    print("=== OFZ 52005 ==="); print(json.dumps(b, ensure_ascii=False, indent=1))
    p=ROOT/"data"/"market_snapshot.json"
    p.write_text(json.dumps({"equity":snap,"ofz":b}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("SAVED", p)
