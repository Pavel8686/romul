import re
from datetime import datetime

"""External data sources for Romul.
Whitelist: iss.moex.com, cbr.ru. Disk cache with TTL.
All responses carry provenance (source, url, fetched_at).
"""
import json, ssl, math, time, hashlib, urllib.request, urllib.parse
from pathlib import Path
from datetime import date, timedelta

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "market_cache"
CACHE.mkdir(parents=True, exist_ok=True)
ALLOW = ("iss.moex.com", "www.cbr.ru", "cbr.ru")
_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE

# ============================================================
# 1. БАЗОВЫЙ СЛОЙ: fetch + cache + whitelist
# ============================================================
def fetch(url, ttl=3600):
    """Fetch JSON from whitelist host with disk cache."""
    host = urllib.parse.urlsplit(url).hostname or ""
    if host not in ALLOW:
        raise ValueError("host not in whitelist: " + host)
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
    f = CACHE / (key + ".json")
    if f.exists() and (time.time() - f.stat().st_mtime) < ttl:
        rec = json.loads(f.read_text(encoding="utf-8"))
        rec["cached"] = True
        return rec
    req = urllib.request.Request(url, headers={"User-Agent": "romul-market/1.0"})
    with urllib.request.urlopen(req, timeout=30, context=_CTX) as r:
        data = json.loads(r.read().decode("utf-8"))
    rec = {"url": url, "fetched": time.time(), "data": data, "cached": False}
    f.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return rec

def _rows(rec, block):
    """Extract rows from ISS block as list of dicts."""
    b = rec["data"].get(block) or {}
    cols = b.get("columns", [])
    return [dict(zip(cols, row)) for row in b.get("data", [])]

# ============================================================
# 2. АЦИИ (MOEX ISS)
# ============================================================
def candles(secid, days=365, board="TQBR", market="shares", engine="stock"):
    """Daily candles for a share. Returns list of dicts."""
    till = date.today()
    frm = till - timedelta(days=days)
    base = ("https://iss.moex.com/iss/engines/%s/markets/%s/boards/%s/securities/%s/candles.json"
            "?from=%s&till=%s&interval=24&iss.meta=off" % (engine, market, board, secid, frm, till))
    out, start = [], 0
    for _ in range(20):
        rows = _rows(fetch(base + "&start=%d" % start), "candles")
        if not rows:
            break
        out.extend(rows)
        start += len(rows)
    return out

def share_snapshot(secid="LKOH", days=365):
    """Full snapshot: price, return, sigma, max_drawdown, cagr."""
    cs = candles(secid, days=days)
    closes = [float(r["close"]) for r in cs if r.get("close") is not None]
    st = _stats(closes)
    st.update({"secid": secid, "source": "iss.moex.com", "type": "share"})
    if cs:
        d0 = cs[0]["begin"][:10]
        d1 = cs[-1]["begin"][:10]
        y = (date.fromisoformat(d1) - date.fromisoformat(d0)).days / 365.25
        st["from"], st["to"], st["years"] = d0, d1, round(y, 4)
        if y > 0 and closes:
            st["cagr"] = (closes[-1] / closes[0]) ** (1.0 / y) - 1.0
    return st

def _stats(closes):
    """Price series statistics."""
    n = len(closes)
    if n < 2:
        return {"n": n}
    rets = [closes[i] / closes[i - 1] - 1.0 for i in range(1, n)]
    m = sum(rets) / len(rets)
    var = sum((r - m) ** 2 for r in rets) / (len(rets) - 1) if len(rets) > 1 else 0.0
    sd = math.sqrt(var)
    peak = closes[0]
    mdd = 0.0
    for c in closes:
        if c > peak:
            peak = c
        dd = (peak - c) / peak if peak else 0.0
        if dd > mdd:
            mdd = dd
    return {
        "n": n,
        "first": closes[0],
        "last": closes[-1],
        "total_return": closes[-1] / closes[0] - 1.0,
        "mean_daily": m,
        "sigma_daily": sd,
        "sigma_annual": sd * math.sqrt(252.0),
        "max_drawdown": mdd,
    }

# ============================================================
# 3. ОБЛИГАЦИИ И ОФЗ (MOEX ISS)
# ============================================================
def bond(secid, board="TQOB"):
    """Bond snapshot: face, coupon, ytm, duration, accrued int."""
    url = ("https://iss.moex.com/iss/engines/stock/markets/bonds/boards/%s/securities/%s.json?iss.meta=off"
           % (board, secid))
    rec = fetch(url)
    sec = _rows(rec, "securities")
    md = _rows(rec, "marketdata")
    s = sec[0] if sec else {}
    m = md[0] if md else {}
    keep_sec = ("SECID", "SHORTNAME", "FACEVALUE", "COUPONPERCENT", "COUPONVALUE",
                "NEXTCOUPON", "ACCRUEDINT", "PREVPRICE", "MATDATE", "COUPONPERIOD")
    out = {k: s.get(k) for k in keep_sec if k in s}
    for k in ("YIELD", "LAST", "DURATION", "BID", "OFFER"):
        if k in m:
            out[k] = m[k]
    out.update({"source": "iss.moex.com", "type": "bond"})
    return out

def ofz_list():
    """List of all OFZ on TQOB board."""
    url = ("https://iss.moex.com/iss/engines/stock/markets/bonds/boards/TQOB/securities.json"
           "?iss.meta=off&iss.only=securities"
           "&securities.columns=SECID,SHORTNAME,PREVPRICE,MATDATE")
    rec = fetch(url, ttl=86400)
    rows = _rows(rec, "securities")
    return [{"secid": r["SECID"], "name": r["SHORTNAME"],
             "price": r.get("PREVPRICE"), "maturity": r.get("MATDATE"),
             "source": "iss.moex.com"} for r in rows if r.get("SECID", "").startswith("SU")]

# ============================================================
# 4. ИНДЕКСЫ (IMOEX, RTS)
# ============================================================
def index_snapshot(code="IMOEX", days=365):
    """Index snapshot (same math as share)."""
    url = ("https://iss.moex.com/iss/statistics/engines/stock/markets/index/analytics/%s.json"
           "?iss.meta=off&limit=10000" % code)
    rec = fetch(url, ttl=7200)
    rows = _rows(rec, "analytics")
    if not rows:
        return {"code": code, "n": 0, "error": "no data"}
    rows = rows[-min(len(rows), days):]
    closes = [float(r["close"]) for r in rows if r.get("close") is not None]
    st = _stats(closes)
    st.update({"code": code, "source": "iss.moex.com", "type": "index"})
    if rows:
        st["from"] = rows[0].get("begindate", "")
        st["to"] = rows[-1].get("begindate", "")
    return st

# ============================================================
# 5. КУРСЫ ВАЛЮТ ЦБ РФ
# ============================================================
def cbr_rates(date_str=None):
    """CBR daily rates. date_str in YYYY-MM-DD or None for today."""
    if date_str is None:
        date_str = date.today().strftime("%Y/%m/%d")
    else:
        date_str = date_str.replace("-", "/")
    url = "https://www.cbr.ru/scripts/XML_daily.asp?date_req=%s" % date_str
    # CBR returns XML, not JSON - we fetch raw and parse
    req = urllib.request.Request(url, headers={"User-Agent": "romul-market/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            xml = r.read().decode("windows-1251")
    except Exception as e:
        return {"error": str(e), "source": "cbr.ru"}
    # Minimal XML parse without external libs
    items = re.findall(r'<Valute[^>]*>(.*?)</Valute>', xml, re.DOTALL)
    out = {}
    for item in items:
        code_m = re.search(r'<CharCode>([^<]+)</CharCode>', item)
        value_m = re.search(r'<Value>([^<]+)</Value>', item)
        nominal_m = re.search(r'<Nominal>([^<]+)</Nominal>', item)
        name_m = re.search(r'<Name>([^<]+)</Name>', item)
        if code_m and value_m:
            code = code_m.group(1)
            value = float(value_m.group(1).replace(",", "."))
            nominal = float(nominal_m.group(1)) if nominal_m else 1.0
            name = name_m.group(1) if name_m else ""
            out[code] = {"value": value, "nominal": nominal,
                         "per_unit": value / nominal, "name": name}
    out["_source"] = "cbr.ru"
    out["_date"] = date_str
    return out

# ============================================================
# 6. ВАЛИДАЦИЯ
# ============================================================
def validate_snapshot(snap):
    """Check snapshot for obvious errors."""
    issues = []
    if snap.get("n", 0) < 10:
        issues.append("too few data points: %d" % snap.get("n"))
    if snap.get("last") is not None and snap["last"] <= 0:
        issues.append("non-positive price: %s" % snap.get("last"))
    if snap.get("sigma_annual") is not None and snap["sigma_annual"] > 2.0:
        issues.append("extreme volatility: %.2f" % snap["sigma_annual"])
    if snap.get("max_drawdown") is not None and snap["max_drawdown"] > 0.8:
        issues.append("extreme drawdown: %.2f" % snap["max_drawdown"])
    return {"valid": len(issues) == 0, "issues": issues}

# ============================================================
# 7. АГРЕГАТОР
# ============================================================
def full_report(shares=None, bonds=None, indices=None):
    """Aggregate report for Romul."""
    shares = shares or ["LKOH", "SBER", "GAZP"]
    bonds = bonds or ["SU26238RMFS2"]  # OFZ 26238
    indices = indices or ["IMOEX", "RTSI"]
    report = {
        "generated_at": time.time(),
        "generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "shares": {},
        "bonds": {},
        "indices": {},
        "fx": {},
        "validation": {},
    }
    for s in shares:
        try:
            snap = share_snapshot(s)
            report["shares"][s] = snap
            report["validation"]["share_" + s] = validate_snapshot(snap)
        except Exception as e:
            report["shares"][s] = {"error": str(e)}
    for b in bonds:
        try:
            report["bonds"][b] = bond(b)
        except Exception as e:
            report["bonds"][b] = {"error": str(e)}
    for i in indices:
        try:
            snap = index_snapshot(i)
            report["indices"][i] = snap
            report["validation"]["index_" + i] = validate_snapshot(snap)
        except Exception as e:
            report["indices"][i] = {"error": str(e)}
    try:
        report["fx"] = cbr_rates()
    except Exception as e:
        report["fx"] = {"error": str(e)}
    return report

if __name__ == "__main__":
    print("=== LKOH ===")
    print(json.dumps(share_snapshot("LKOH", days=30), indent=2, ensure_ascii=False))
    print("\n=== OFZ 26238 ===")
    print(json.dumps(bond("SU26238RMFS2"), indent=2, ensure_ascii=False))
    print("\n=== IMOEX ===")
    print(json.dumps(index_snapshot("IMOEX", days=30), indent=2, ensure_ascii=False))
    print("\n=== CBR rates ===")
    fx = cbr_rates()
    print("USD:", fx.get("USD"))
    print("EUR:", fx.get("EUR"))
    print("CNY:", fx.get("CNY"))
    print("\n=== Validation ===")
    print(json.dumps(validate_snapshot(share_snapshot("LKOH")), indent=2))

# === LIVE MARKET LAYER v5 (board-agnostic, verified) =====================
import re as _re_live
import json as _json_live
import ssl as _ssl_live
import urllib.request as _urlreq_live
from datetime import datetime as _dt_live, date as _date_live, timedelta as _td_live

_LIVE_CTX = _ssl_live.create_default_context()
_LIVE_CTX.check_hostname = False
_LIVE_CTX.verify_mode = _ssl_live.CERT_NONE
_LIVE_UA = {"User-Agent": "Mozilla/5.0 romul-market/1.0"}
_LIVE_TICKERS = ["LKOH","SBER","GAZP","YDEX","ROSN","NVTK","GMKN","TATN",
                 "SNGS","MOEX","PLZL","CHMF","MTSS","AFLT","VTBR","IRAO","ALRS"]


def _live_get(url, timeout=15):
    req = _urlreq_live.Request(url, headers=_LIVE_UA)
    with _urlreq_live.urlopen(req, timeout=timeout, context=_LIVE_CTX) as r:
        return _json_live.loads(r.read().decode("utf-8"))


def _live_rows(block):
    cols = block.get("columns", [])
    return [dict(zip(cols, row)) for row in (block.get("data") or [])]


def _live_num(v):
    try:
        if v is None or v == "":
            return None
        return float(v)
    except Exception:
        return None


def _live_fmt(v, suffix="", nd=2):
    if v is None:
        return "н/д"
    return ("{:." + str(nd) + "f}").format(v) + suffix


def bond_snapshot_live(isin):
    """Снапшот облигации MOEX ISS БЕЗ указания board (TQCB/TQOB/TQIR)."""
    isin = (isin or "").upper().strip()
    url = ("https://iss.moex.com/iss/engines/stock/markets/bonds/securities/"
           + isin + ".json?iss.meta=off")
    d = _live_get(url)
    secs = _live_rows(d.get("securities", {}))
    mds = _live_rows(d.get("marketdata", {}))
    if not secs:
        return {"isin": isin, "ok": False}
    by_board = {}
    for m in mds:
        by_board.setdefault(m.get("BOARDID"), []).append(m)
    best, best_score = None, -1.0
    for s in secs:
        for m in by_board.get(s.get("BOARDID"), [{}]):
            trades = _live_num(m.get("NUMTRADES")) or 0.0
            val = _live_num(m.get("VALTODAY")) or 0.0
            has_px = any(_live_num(m.get(k)) is not None for k in
                         ("LAST", "LCURRENTPRICE", "WAPRICE", "MARKETPRICE"))
            has_px = has_px or (_live_num(s.get("PREVPRICE")) is not None)
            score = (1000.0 if has_px else 0.0) + trades + val / 1e6
            if s.get("BOARDID") in ("TQCB", "TQOB", "TQIR", "TQOD", "EQOB"):
                score += 5000.0
            if score > best_score:
                best_score, best = score, (s, m)
    s, m = best
    face = _live_num(s.get("FACEVALUE")) or 1000.0
    price_pct, price_src = None, None
    for k, lbl in (("LAST","last"),("LCURRENTPRICE","lcurrent"),("WAPRICE","wap"),
                   ("MARKETPRICE","marketprice"),("CLOSEPRICE","close")):
        v = _live_num(m.get(k))
        if v is not None and v > 0:
            price_pct, price_src = v, lbl
            break
    if price_pct is None:
        for k, lbl in (("PREVPRICE","prevprice"),("PREVLEGALCLOSEPRICE","prevlegalclose"),
                       ("PREVWAPRICE","prevwap")):
            v = _live_num(s.get(k))
            if v is not None and v > 0:
                price_pct, price_src = v, lbl
                break
    nkd = _live_num(s.get("ACCRUEDINT"))
    mat = s.get("MATDATE")
    days = None
    if mat and mat != "0000-00-00":
        try:
            days = (_date_live.fromisoformat(mat) - _date_live.today()).days
        except Exception:
            days = None
    clean_rub = round(face * price_pct / 100.0, 2) if price_pct is not None else None
    dirty_rub = round(clean_rub + nkd, 2) if (clean_rub is not None and nkd is not None) else None
    out = {
        "isin": isin, "ok": True, "board": s.get("BOARDID"),
        "shortname": s.get("SHORTNAME"), "full_name": s.get("SECNAME"),
        "face": face, "coupon_pct": _live_num(s.get("COUPONPERCENT")),
        "coupon_rub": _live_num(s.get("COUPONVALUE")),
        "coupon_period": s.get("COUPONPERIOD"), "next_coupon": s.get("NEXTCOUPON"),
        "nkd": nkd, "maturity": mat, "days": days,
        "dur": _live_num(m.get("DURATION")),
        "price_pct": price_pct, "price_src": price_src,
        "price_rub": clean_rub, "dirty": dirty_rub,
        "ytm": _live_num(m.get("YIELD")), "list_level": s.get("LISTLEVEL"),
        "trades": _live_num(m.get("NUMTRADES")), "val": _live_num(m.get("VALTODAY")),
        "bid": _live_num(m.get("BID")), "offer": _live_num(m.get("OFFER")),
        "prev_date": s.get("PREVDATE"), "upd": m.get("UPDATETIME"), "warn": [],
    }
    if days is not None and days <= 90 and price_pct is not None and price_pct < 95:
        out["warn"].append("ДИСТРЕСС-СИГНАЛ: до погашения " + str(days) +
                           " дн., цена " + str(price_pct) +
                           "% номинала — рынок закладывает риск неисполнения обязательств.")
    if out["ytm"] is not None and out["ytm"] > 100:
        out["warn"].append("YTM=" + str(out["ytm"]) + "% — артефакт годовой экстраполяции при дюрации "
                           + str(out["dur"]) + " дн. НЕ реальная годовая доходность.")
    if out["list_level"] == 3:
        out["warn"].append("3-й уровень листинга — повышенный риск эмитента.")
    return out


def share_snapshot_live(secid):
    secid = (secid or "").upper().strip()
    url = ("https://iss.moex.com/iss/engines/stock/markets/shares/securities/"
           + secid + ".json?iss.meta=off")
    d = _live_get(url)
    secs = _live_rows(d.get("securities", {}))
    mds = _live_rows(d.get("marketdata", {}))
    if not secs:
        return {"secid": secid, "ok": False}
    by_board = {}
    for m in mds:
        by_board.setdefault(m.get("BOARDID"), []).append(m)
    best, best_score = None, -1.0
    for s in secs:
        for m in by_board.get(s.get("BOARDID"), [{}]):
            score = (_live_num(m.get("NUMTRADES")) or 0.0)
            if s.get("BOARDID") == "TQBR":
                score += 5000.0
            if score > best_score:
                best_score, best = score, (s, m)
    s, m = best
    px = None
    for k in ("LAST", "LCURRENTPRICE", "WAPRICE", "MARKETPRICE"):
        v = _live_num(m.get(k))
        if v is not None and v > 0:
            px = v
            break
    if px is None:
        px = _live_num(s.get("PREVPRICE"))
    return {"secid": secid, "ok": True, "board": s.get("BOARDID"),
            "name": s.get("SECNAME"), "shortname": s.get("SHORTNAME"),
            "price": px, "prev": _live_num(s.get("PREVPRICE")),
            "prev_date": s.get("PREVDATE"), "trades": _live_num(m.get("NUMTRADES")),
            "val": _live_num(m.get("VALTODAY")), "list_level": s.get("LISTLEVEL"),
            "upd": m.get("UPDATETIME")}


def period_return_live(secid, days=45, board="TQBR", market="shares"):
    """Честная доходность ЗА ПЕРИОД без годовой экстраполяции."""
    till = _date_live.today()
    frm = till - _td_live(days=days)
    url = ("https://iss.moex.com/iss/history/engines/stock/markets/" + market +
           "/boards/" + board + "/securities/" + secid + ".json?iss.meta=off&from=" +
           str(frm) + "&till=" + str(till) + "&history.columns=TRADEDATE,CLOSE")
    rows = [r for r in _live_rows(_live_get(url).get("history", {}))
            if _live_num(r.get("CLOSE"))]
    if len(rows) < 2:
        return None
    p0 = _live_num(rows[0]["CLOSE"])
    p1 = _live_num(rows[-1]["CLOSE"])
    if not p0:
        return None
    return {"from": rows[0]["TRADEDATE"], "to": rows[-1]["TRADEDATE"],
            "n": len(rows), "ret_pct": round((p1 / p0 - 1) * 100, 2)}


def get_live_market_context(query):
    """Блок проверенных данных MOEX по ISIN/тикерам. Пустая строка = триггера нет."""
    q = query or ""
    isins = []
    for mt in _re_live.finditer(r"\bRU[A-Z0-9]{10}\b", q, _re_live.I):
        v = mt.group(0).upper()
        if v not in isins:
            isins.append(v)
    found = [t for t in _LIVE_TICKERS if _re_live.search(r"\b" + t + r"\b", q, _re_live.I)]
    if not isins and not found:
        return ""
    today = _dt_live.now().strftime("%d.%m.%Y")
    bar = "=" * 70
    L = ["", bar, "ПРОВЕРЕННЫЕ РЫНОЧНЫЕ ДАННЫЕ MOEX ISS — на " + today, bar]
    for isin in isins:
        try:
            b = bond_snapshot_live(isin)
        except Exception as e:
            L.append("[ISIN " + isin + "] ОШИБКА ЗАПРОСА: " + str(e)[:70] + " — данных нет, НЕ выдумывать.")
            continue
        if not b.get("ok"):
            L.append("[ISIN " + isin + "] НЕ НАЙДЕНА на MOEX в рынке облигаций — НЕ выдумывать эмитента и цену.")
            continue
        L.append("ОБЛИГАЦИЯ " + str(b["shortname"]) + " (" + str(b["full_name"]) + ") | ISIN "
                 + isin + " | режим " + str(b["board"]))
        L.append("  Номинал: " + _live_fmt(b["face"], " руб.", 0) + " | Купон: "
                 + _live_fmt(b["coupon_pct"], "% годовых") + " = " + _live_fmt(b["coupon_rub"], " руб.")
                 + " каждые " + str(b["coupon_period"]) + " дн.")
        L.append("  Цена: " + _live_fmt(b["price_pct"], "% номинала") + " = " + _live_fmt(b["price_rub"], " руб.")
                 + " (поле " + str(b["price_src"]) + ") | НКД: " + _live_fmt(b["nkd"], " руб.")
                 + " | Полная цена: " + _live_fmt(b["dirty"], " руб."))
        L.append("  Bid/Offer: " + _live_fmt(b["bid"], "%") + " / " + _live_fmt(b["offer"], "%")
                 + " | Сделок: " + str(b["trades"]) + " | Оборот: " + _live_fmt(b["val"], " руб.", 0))
        L.append("  Погашение: " + str(b["maturity"]) + " (осталось " + str(b["days"])
                 + " дн.) | Ближайший купон: " + str(b["next_coupon"])
                 + " | Дюрация: " + _live_fmt(b["dur"], " дн.", 0))
        L.append("  YTM (поле MOEX): " + _live_fmt(b["ytm"], "%") + " | Уровень листинга: "
                 + str(b["list_level"]) + " | Данные на: " + str(b["prev_date"])
                 + ", обновление " + str(b["upd"]))
        for w in b["warn"]:
            L.append("  ВНИМАНИЕ: " + w)
        L.append("")
    for t in found:
        try:
            s = share_snapshot_live(t)
            if not s.get("ok"):
                L.append("[" + t + "] НЕ НАЙДЕНА на MOEX — НЕ выдумывать цену.")
                continue
            L.append("АКЦИЯ " + str(s["shortname"]) + " (" + str(s["name"]) + ") | " + t
                     + " | режим " + str(s["board"]))
            L.append("  Цена последняя: " + _live_fmt(s["price"], " руб.") + " | Пред. закрытие: "
                     + _live_fmt(s["prev"], " руб.") + " (" + str(s["prev_date"]) + ")")
            L.append("  Сделок: " + str(s["trades"]) + " | Оборот: " + _live_fmt(s["val"], " руб.", 0)
                     + " | Уровень листинга: " + str(s["list_level"]) + " | Обновление " + str(s["upd"]))
            pr = period_return_live(t)
            if pr:
                L.append("  Доходность ЗА ПЕРИОД " + str(pr["from"]) + ".." + str(pr["to"]) + " ("
                         + str(pr["n"]) + " сессий): " + str(pr["ret_pct"]) + "% (без годовой экстраполяции)")
            L.append("")
        except Exception as e:
            L.append("[" + t + "] ОШИБКА ЗАПРОСА: " + str(e)[:70] + " — данных нет, НЕ выдумывать.")
    L += [bar, "ПРАВИЛА ОТВЕТА:",
          "1. Используй ТОЛЬКО цифры выше. Отсутствующее поле = 'н/д', не подставляй предположения.",
          "2. Цена облигации в % номинала; рубли = номинал * %/100 + НКД. Не путай % и рубли.",
          "3. Если цифры пользователя расходятся с данными — приведи ОБЕ величины и укажи источник MOEX. Не соглашайся автоматически и не отвергай автоматически.",
          "4. YTM > 100% при короткой дюрации — артефакт экстраполяции, а не годовая доходность. Объясни это.",
          "5. Прогноз и точки входа/выхода давай только как сценарий с допущениями, не как факт.",
          "6. Запрещено выдумывать эмитентов, отрасли, даты, купоны и источники.",
          bar, ""]
    return "\n".join(L)
# === END LIVE MARKET LAYER v5 ============================================
