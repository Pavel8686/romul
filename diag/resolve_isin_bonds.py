"""ISIN -> SECID resolver + real bond data from MOEX ISS."""
import json, ssl, time, hashlib, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(r"G:\Romul")
CACHE = ROOT / "data" / "market_cache"
CACHE.mkdir(parents=True, exist_ok=True)
ALLOW = ("iss.moex.com",)
_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE

ISINS = ["RU000A10B9Q9", "RU000A107RZ0", "RU000A107G22"]

def fetch(url, ttl=86400):
    host = urllib.parse.urlsplit(url).hostname or ""
    if host not in ALLOW:
        raise ValueError("host not in whitelist: " + host)
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
    f = CACHE / (key + ".json")
    if f.exists() and (time.time() - f.stat().st_mtime) < ttl:
        return json.loads(f.read_text(encoding="utf-8"))["data"]
    req = urllib.request.Request(url, headers={"User-Agent": "romul-resolver/1.0"})
    with urllib.request.urlopen(req, timeout=30, context=_CTX) as r:
        data = json.loads(r.read().decode("utf-8"))
    rec = {"url": url, "fetched": time.time(), "data": data}
    f.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return data

def resolve_isin(isin):
    """MOEX ISS search: ISIN -> list of (secid, shortname, isin)."""
    url = ("https://iss.moex.com/iss/securities.json?iss.meta=off"
           "&iss.only=securities"
           "&securities.columns=secid,shortname,isin,name,type,group"
           "&q=%s" % urllib.parse.quote(isin))
    data = fetch(url)
    sec = data.get("securities") or {}
    cols = sec.get("columns", [])
    rows = sec.get("data", [])
    out = []
    for row in rows:
        d = dict(zip(cols, row))
        if d.get("isin") == isin:
            out.append(d)
    return out

def bond_data(secid, board="TQOB"):
    """Get full bond data from MOEX ISS."""
    url = ("https://iss.moex.com/iss/engines/stock/markets/bonds/boards/%s/securities/%s.json?iss.meta=off"
           % (board, secid))
    data = fetch(url)
    sec_rows = (data.get("securities") or {}).get("data", [])
    sec_cols = (data.get("securities") or {}).get("columns", [])
    md_rows = (data.get("marketdata") or {}).get("data", [])
    md_cols = (data.get("marketdata") or {}).get("columns", [])
    s = dict(zip(sec_cols, sec_rows[0])) if sec_rows else {}
    m = dict(zip(md_cols, md_rows[0])) if md_rows else {}
    return {"secid": secid, "securities": s, "marketdata": m}

print("=" * 70)
print("ISIN RESOLVER + BOND DATA")
print("=" * 70)
for isin in ISINS:
    print("\n--- ISIN: %s ---" % isin)
    matches = resolve_isin(isin)
    if not matches:
        print("  NOT FOUND on MOEX")
        continue
    for m in matches[:3]:
        print("  Found: secid=%s shortname=%s type=%s" % (
            m.get("secid"), m.get("shortname"), m.get("type")))
        if m.get("type") in ("bond", "corpbond", "ofz_bond"):
            bd = bond_data(m["secid"])
            s = bd["securities"]
            md = bd["marketdata"]
            print("    SHORTNAME: %s" % s.get("SHORTNAME"))
            print("    FACEVALUE: %s" % s.get("FACEVALUE"))
            print("    COUPONPERCENT: %s%%" % s.get("COUPONPERCENT"))
            print("    COUPONVALUE: %s" % s.get("COUPONVALUE"))
            print("    NEXTCOUPON: %s" % s.get("NEXTCOUPON"))
            print("    MATDATE: %s" % s.get("MATDATE"))
            print("    ACCRUEDINT (NKD): %s" % s.get("ACCRUEDINT"))
            print("    PREVPRICE: %s%%" % s.get("PREVPRICE"))
            print("    LAST: %s" % md.get("LAST"))
            print("    YIELD: %s%%" % md.get("YIELD"))
            print("    DURATION: %s days" % md.get("DURATION"))
