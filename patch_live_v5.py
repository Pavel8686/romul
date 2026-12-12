# -*- coding: utf-8 -*-
import re, sys, shutil, py_compile
from pathlib import Path
from datetime import datetime

F = Path(r"G:\Romul\scripts\external_sources.py")
BK = Path(r"G:\Romul\_backup_patch") / ("external_sources_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".py")
BK.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(F, BK)
print("backup:", BK.name)

NEW_CODE = r'''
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
'''

src = F.read_text(encoding="utf-8-sig")

# вырезаем старый get_live_market_context по границам top-level def
hdr = re.search(r"^def get_live_market_context\s*\(", src, re.M)
if hdr:
    start = hdr.start()
    nl = src.find("\n", start)
    if nl == -1:
        nl = len(src)
    nxt = re.search(r"^(?:def |class |if __name__)", src[nl + 1:], re.M)
    end = nl + 1 + nxt.start() if nxt else len(src)
    src = src[:start] + src[end:]
    print("old get_live_market_context removed")

# вырезаем предыдущую версию live-слоя, если есть
src = re.sub(r"# === LIVE MARKET LAYER v5.*?# === END LIVE MARKET LAYER v5 =+\n?",
             "", src, flags=re.DOTALL)

src = src.rstrip() + "\n\n" + NEW_CODE.strip() + "\n"
F.write_text(src, encoding="utf-8")

# ---------- ГЕЙТЫ ----------
gates = {}
try:
    py_compile.compile(str(F), doraise=True)
    gates["compile"] = True
except Exception as e:
    gates["compile"] = False
    print("COMPILE FAIL:", e)

body = F.read_text(encoding="utf-8")
gates["single_def"] = body.count("def get_live_market_context(") == 1
gates["cyrillic_ok"] = ("ОБЛИГАЦИЯ" in body and "ПРАВИЛА ОТВЕТА" in body and "???" not in body)
gates["no_ascii_damage"] = "???????" not in body

sys.path.insert(0, r"G:\Romul")
try:
    from scripts.external_sources import get_live_market_context as g
    pos = g("облигация RU000A10B9Q9 и акции LKOH")
    neg = g("привет как дела")
    gates["live_bond"] = ("ГЛОРАКС" in pos and "TQCB" in pos and "25.5" in pos)
    gates["live_share"] = ("ЛУКОЙЛ" in pos)
    gates["negative_empty"] = (neg == "")
    gates["runtime_cyrillic"] = ("???" not in pos)
except Exception as e:
    gates["live_bond"] = False
    print("RUNTIME FAIL:", type(e).__name__, e)

print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)

if not all(gates.values()):
    shutil.copy2(BK, F)
    print("\nROLLBACK: restored from backup")
    sys.exit(1)

print("\nALL GATES PASSED")
print(pos[:1400])
