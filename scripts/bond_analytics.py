# -*- coding: utf-8 -*-
"""bond_analytics.py v1.0 - детерминированная аналитика облигаций MOEX ISS.

Без LLM. Входные числа - только поля MOEX. Все допущения перечислены явно.
Режимы торгов определяются автоматически (TQCB/TQOB/TQIR/...), не хардкодятся.
"""
import json
import ssl
import time
import urllib.request
from datetime import date, datetime

WHITELIST = ("iss.moex.com",)
_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE
_UA = {"User-Agent": "Mozilla/5.0 romul-bond-analytics/1.0"}
PREF_BOARDS = ("TQCB", "TQOB", "TQIR", "TQOD", "EQOB")


_CACHE = {}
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
    raise last


def _rows(block):
    cols = block.get("columns", [])
    return [dict(zip(cols, row)) for row in (block.get("data") or [])]


def _num(v):
    try:
        if v is None or v == "":
            return None
        return float(v)
    except Exception:
        return None


def _date(s):
    try:
        if not s or s == "0000-00-00":
            return None
        return date.fromisoformat(s)
    except Exception:
        return None


def _fmt(v, suffix="", nd=2):
    if v is None:
        return "н/д"
    return ("{:." + str(nd) + "f}").format(v) + suffix


def _val(row):
    v = _num(row.get("value_rub"))
    if v is None:
        v = _num(row.get("value"))
    return v or 0.0


def snapshot(isin):
    """Снапшот без указания board: MOEX вернёт все режимы, выбираем ликвидный."""
    isin = (isin or "").upper().strip()
    d = _get("https://iss.moex.com/iss/engines/stock/markets/bonds/securities/"
             + isin + ".json?iss.meta=off")
    secs = _rows(d.get("securities", {}))
    mds = _rows(d.get("marketdata", {}))
    if not secs:
        return None
    by_board = {}
    for m in mds:
        by_board.setdefault(m.get("BOARDID"), []).append(m)
    best, best_score = None, -1.0
    for s in secs:
        for m in by_board.get(s.get("BOARDID"), [{}]):
            trades = _num(m.get("NUMTRADES")) or 0.0
            val = _num(m.get("VALTODAY")) or 0.0
            has_px = any(_num(m.get(k)) is not None for k in
                         ("LAST", "LCURRENTPRICE", "WAPRICE", "MARKETPRICE"))
            has_px = has_px or (_num(s.get("PREVPRICE")) is not None)
            score = (1000.0 if has_px else 0.0) + trades + val / 1e6
            if s.get("BOARDID") in PREF_BOARDS:
                score += 5000.0
            if score > best_score:
                best_score, best = score, (s, m)
    s, m = best
    face = _num(s.get("FACEVALUE")) or 1000.0
    pct, field = None, None
    for k in ("LAST", "LCURRENTPRICE", "WAPRICE", "MARKETPRICE", "CLOSEPRICE"):
        v = _num(m.get(k))
        if v is not None and v > 0:
            pct, field = v, k
            break
    if pct is None:
        for k in ("PREVPRICE", "PREVLEGALCLOSEPRICE", "PREVWAPRICE"):
            v = _num(s.get(k))
            if v is not None and v > 0:
                pct, field = v, k
                break
    return {"isin": isin, "board": s.get("BOARDID"),
            "shortname": s.get("SHORTNAME"), "fullname": s.get("SECNAME"),
            "face": face, "faceunit": s.get("FACEUNIT"),
            "price_pct": pct, "price_field": field,
            "nkd": _num(s.get("ACCRUEDINT")),
            "coupon_pct": _num(s.get("COUPONPERCENT")),
            "coupon_rub": _num(s.get("COUPONVALUE")),
            "coupon_period": s.get("COUPONPERIOD"),
            "next_coupon": s.get("NEXTCOUPON"), "matdate": s.get("MATDATE"),
            "list_level": s.get("LISTLEVEL"), "trades": _num(m.get("NUMTRADES")),
            "valtoday": _num(m.get("VALTODAY")),
            "bid": _num(m.get("BID")), "offer": _num(m.get("OFFER")),
            "ytm_moex": _num(m.get("YIELD")), "duration": _num(m.get("DURATION")),
            "prevdate": s.get("PREVDATE"), "upd": m.get("UPDATETIME")}


def schedule(isin):
    """Точный график купонов, амортизаций и оферт из bondization.json."""
    isin = (isin or "").upper().strip()
    d = _get("https://iss.moex.com/iss/securities/" + isin
             + "/bondization.json?iss.meta=off&limit=300")
    return {"coupons": _rows(d.get("coupons", {})),
            "amortizations": _rows(d.get("amortizations", {})),
            "offers": _rows(d.get("offers", {}))}


def xirr(cfs, lo=-0.9999, hi=1000.0, iters=400):
    """IRR по фактическим датам, ACT/365. Граница расширяетсяавтоматически при экстремальной доходности."""
    if not cfs or len(cfs) < 2:
        return None
    t0 = cfs[0][0]

    def npv(r):
        total = 0.0
        for d, a in cfs:
            yrs = (d - t0).days / 365.0
            total += a / ((1.0 + r) ** yrs)
        return total

    flo = npv(lo)
    fhi = npv(hi)
    tries = 0
    while flo * fhi > 0 and tries < 12:
        hi *= 10.0
        fhi = npv(hi)
        tries += 1
    if flo * fhi > 0:
        return None
    for _ in range(iters):
        mid = (lo + hi) / 2.0
        fm = npv(mid)
        if flo * fm <= 0:
            hi = mid
        else:
            lo = mid
            flo = fm
    return (lo + hi) / 2.0


def analyze(isin, tax=0.13, fee_pct=0.0, targets=(0.20, 0.25, 0.30, 0.35)):
    """Полный расчёт до погашения. tax - НДФЛ, fee_pct - комиссия брокера в %."""
    s = snapshot(isin)
    if s is None:
        return {"ok": False, "isin": isin, "reason": "не найдена на MOEX в рынке облигаций"}
    if s["price_pct"] is None:
        return {"ok": False, "isin": isin, "reason": "нет цены ни в одном поле MOEX", "snap": s}

    sch = schedule(isin)
    today = date.today()
    cp = [r for r in sch["coupons"] if _date(r.get("coupondate")) and _date(r["coupondate"]) > today]
    cp.sort(key=lambda r: r["coupondate"])
    am = [r for r in sch["amortizations"] if _date(r.get("amortdate")) and _date(r["amortdate"]) > today]
    am.sort(key=lambda r: r["amortdate"])
    of = [r for r in sch["offers"] if _date(r.get("offerdate")) and _date(r["offerdate"]) > today]
    of.sort(key=lambda r: r["offerdate"])

    face = s["face"]
    pct = s["price_pct"]
    nkd = s["nkd"] or 0.0
    clean = round(face * pct / 100.0, 2)
    fee = round(clean * fee_pct / 100.0, 2)
    dirty = round(clean + nkd + fee, 2)

    if not am and _date(s["matdate"]):
        am = [{"amortdate": s["matdate"], "value_rub": face}]
    if not am:
        return {"ok": False, "isin": isin, "reason": "нет графика погашения", "snap": s}

    cp_gross = round(sum(_val(r) for r in cp), 2)
    red_gross = round(sum(_val(r) for r in am), 2)
    last_date = _date(am[-1]["amortdate"])
    days = (last_date - today).days

    def build(price_pct):
        cl = round(face * price_pct / 100.0, 2)
        fe = round(cl * fee_pct / 100.0, 2)
        dy = round(cl + nkd + fe, 2)
        t_cp = cp_gross * tax
        g = red_gross - cl
        t_g = max(g, 0.0) * tax
        flows = [(today, -dy)]
        for r in cp:
            flows.append((_date(r["coupondate"]), _val(r) * (1.0 - tax)))
        for r in am:
            flows.append((_date(r["amortdate"]), _val(r)))
        flows[-1] = (flows[-1][0], flows[-1][1] - t_g)
        flows.sort(key=lambda x: x[0])
        return dy, xirr(flows)

    tax_cp = round(cp_gross * tax, 2)
    gain = round(red_gross - clean, 2)
    tax_gain = round(max(gain, 0.0) * tax, 2)
    net_in = round(cp_gross - tax_cp + red_gross - tax_gain, 2)
    profit = round(net_in - dirty, 2)
    period_pct = round(profit / dirty * 100.0, 2) if dirty else None
    ann_simple = round(period_pct * 365.0 / days, 2) if (period_pct is not None and days > 0) else None
    _, irr = build(pct)

    grid = []
    for delta in (-10, -5, -2, 0, 2, 5, 10):
        p = round(pct + delta, 2)
        if p <= 0:
            continue
        dy, y = build(p)
        grid.append({"price_pct": p, "dirty": dy,
                     "ytm_net": (round(y * 100, 2) if y is not None else None)})

    # --- точка входа: честная цена под целевую net-доходность (алгебра, без перебора) ---
    inflows = []
    for r in cp:
        inflows.append((_date(r["coupondate"]), _val(r) * (1.0 - tax)))
    for r in am:
        inflows.append((_date(r["amortdate"]), _val(r)))
    y_last = (last_date - today).days / 365.0
    f_fee = fee_pct / 100.0

    def fair_price(t):
        """Максимальная цена покупки, при которой net-XIRR >= t. Решается аналитически."""
        if t is None or t <= -0.9999:
            return None
        base = 1.0 + t
        pv = 0.0
        for d, a in inflows:
            pv += a / (base ** ((d - today).days / 365.0))
        k = tax / (base ** y_last)
        denom = 1.0 - k / (1.0 + f_fee)
        if denom <= 0:
            return None
        dy = (pv - k * red_gross - k * nkd / (1.0 + f_fee)) / denom
        cl = (dy - nkd) / (1.0 + f_fee)
        if cl >= red_gross:
            dy = pv
            cl = (dy - nkd) / (1.0 + f_fee)
        if cl <= 0 or dy <= 0:
            return None
        return round(cl / face * 100.0, 2), round(dy, 2)

    entry = []
    for t in targets:
        fp = fair_price(t)
        entry.append({"target_net_pct": round(t * 100, 2),
                      "max_price_pct": (fp[0] if fp else None),
                      "max_dirty": (fp[1] if fp else None)})

    warn = []
    distress = False
    if days <= 90 and pct < 95:
        distress = True
        warn.append("ДИСТРЕСС: до погашения " + str(days) + " дн., цена " + str(pct)
                    + "% номинала - рынок закладывает риск неисполнения обязательств.")
    if pct < 80:
        distress = True
        warn.append("ДИСТРЕСС: цена " + str(pct) + "% номинала - рынок оценивает возврат номинала ниже 100%.")
    if s["ytm_moex"] is not None and s["ytm_moex"] > 100:
        warn.append("YTM MOEX " + str(s["ytm_moex"]) + "% - артефакт годовой экстраполяции при дюрации "
                    + str(s["duration"]) + " дн. Не является годовой доходностью.")
    if s["list_level"] == 3:
        warn.append("3-й уровень листинга - минимальные требования к эмитенту.")
    if of:
        warn.append("Есть будущая оферта " + str(of[0].get("offerdate"))
                    + " - расчёт до погашения может не реализоваться; проверяйте условия оферты.")
    if any(_num(r.get("valueprc")) is not None for r in cp):
        rates = sorted(set(_num(r.get("valueprc")) for r in cp if _num(r.get("valueprc")) is not None))
        if len(rates) > 1:
            warn.append("Купон плавающий: в графике ставки " + str(rates)
                        + "% - будущие купоны могут измениться.")

    recovery = []
    if distress:
        for rec in (0.4, 0.5, 0.6, 0.7, 0.8):
            net_def = round(rec * red_gross - dirty, 2)
            be = None
            if profit > 0 and net_def < 0:
                be = round(profit / (profit - net_def) * 100.0, 1)
            recovery.append({"recovery_pct": round(rec * 100, 0),
                             "profit_if_default": net_def,
                             "breakeven_default_prob_pct": be})

    return {"ok": True, "asof": today.isoformat(), "snap": s,
            "clean": clean, "nkd": nkd, "fee": fee, "dirty": dirty,
            "coupons_n": len(cp), "coupons": cp, "amortizations": am, "offers": of,
            "cp_gross": cp_gross, "red_gross": red_gross,
            "tax_cp": tax_cp, "gain": gain, "tax_gain": tax_gain,
            "net_in": net_in, "profit": profit,
            "days": days, "period_pct": period_pct, "ann_simple": ann_simple,
            "xirr_net": (round(irr * 100, 2) if irr is not None else None),
            "grid": grid, "entry": entry,
            "distress": distress, "warn": warn, "recovery": recovery,
            "tax_rate": tax, "fee_pct": fee_pct}


def format_report(a):
    if not a.get("ok"):
        return ("[ISIN " + str(a.get("isin")) + "] РАСЧЁТ НЕВОЗМОЖЕН: "
                + str(a.get("reason")) + ". Данные не подставляются по предположению.")
    s = a["snap"]
    bar = "=" * 72
    L = [bar,
         "АНАЛИТИКА ОБЛИГАЦИИ (детерминированный расчёт, без LLM) - на " + a["asof"],
         bar,
         str(s["shortname"]) + " | " + str(s["fullname"]),
         "ISIN " + s["isin"] + " | режим " + str(s["board"])
         + " | уровень листинга " + str(s["list_level"]),
         "",
         "ЦЕНА И СТОИМОСТЬ ПОКУПКИ",
         "  Цена: " + _fmt(s["price_pct"], "% номинала") + " (поле MOEX " + str(s["price_field"]) + ")",
         "  Номинал: " + _fmt(s["face"], " руб.", 0) + " | НКД: " + _fmt(a["nkd"], " руб."),
         "  Чистая цена: " + _fmt(a["clean"], " руб.") + " | Комиссия: " + _fmt(a["fee"], " руб."),
         "  К уплате за 1 шт: " + _fmt(a["dirty"], " руб."),
         "  Bid/Offer: " + _fmt(s["bid"], "%") + " / " + _fmt(s["offer"], "%")
         + " | Сделок: " + str(s["trades"]) + " | Оборот: " + _fmt(s["valtoday"], " руб.", 0),
         "",
         "ДЕНЕЖНЫЙ ПОТОК ДО ПОГАШЕНИЯ (график MOEX, только будущие выплаты)",
         "  Купон текущий: " + _fmt(s["coupon_pct"], "% годовых") + " = "
         + _fmt(s["coupon_rub"], " руб.") + " каждые " + str(s["coupon_period"]) + " дн.",
         "  Будущих купонов: " + str(a["coupons_n"]) + " на сумму " + _fmt(a["cp_gross"], " руб."),
         "  Погашение номинала: " + _fmt(a["red_gross"], " руб.")
         + " | дата " + str(a["amortizations"][-1]["amortdate"])
         + " | осталось " + str(a["days"]) + " дн."]
    for r in a["coupons"][:4]:
        L.append("    купон " + str(r["coupondate"]) + " : " + _fmt(_val(r), " руб."))
    if a["coupons_n"] > 4:
        L.append("    ... и ещё " + str(a["coupons_n"] - 4))
    L += ["",
          "НАЛОГИ (НДФЛ " + str(round(a["tax_rate"] * 100)) + "%)",
          "  С купонов: -" + _fmt(a["tax_cp"], " руб."),
          "  Финрезультат: " + _fmt(a["gain"], " руб.") + " -> налог -" + _fmt(a["tax_gain"], " руб."),
          "",
          "РЕЗУЛЬТАТ ПРИ УДЕРЖАНИИ ДО ПОГАШЕНИЯ",
          "  Получено net: " + _fmt(a["net_in"], " руб.") + " | Уплачено: " + _fmt(a["dirty"], " руб."),
          "  Чистая прибыль: " + _fmt(a["profit"], " руб.")
          + " (" + _fmt(a["period_pct"], "%") + " за " + str(a["days"]) + " дн.)",
          "  Простая годовая (без реинвеста): " + _fmt(a["ann_simple"], "%")
          + ("  <-- экстраполяция короткого срока, не ориентир" if a["days"] <= 90 else ""),
          "  XIRR net (ACT/365, с реинвестом): " + _fmt(a["xirr_net"], "%")
          + ("  <-- УСЛОВНО: при полном исполнении, см. сценарии дефолта" if a["distress"] else ""),
          "  YTM из поля MOEX (брутто, для справки): " + _fmt(s["ytm_moex"], "%"),
          "",
          "ЦЕНА -> ДОХОДНОСТЬ (net XIRR при разных ценах покупки)"]
    for g in a["grid"]:
        mark = "  <-- текущая" if abs(g["price_pct"] - s["price_pct"]) < 0.005 else ""
        L.append("  " + _fmt(g["price_pct"], "%") + " = " + _fmt(g["dirty"], " руб.")
                 + "  ->  " + _fmt(g["ytm_net"], "% годовых") + mark)
    if a["distress"]:
        L += ["",
              "ТОЧКА ВХОДА - УСЛОВНО, ТОЛЬКО ПРИ ПОЛНОМ ИСПОЛНЕНИИ ОБЯЗАТЕЛЬСТВ",
              "  ВНИМАНИЕ: при дистресс-цене эти уровни НЕ ориентир для покупки.",
              "  Решение принимай по сценариям дефолта ниже, а не по этим ценам."]
    else:
        L += ["",
              "ТОЧКА ВХОДА ПОД ЦЕЛЕВУЮ ДОХОДНОСТЬ (расчёт из целевой net-доходности)"]
    for e in a["entry"]:
        if e["max_price_pct"] is None:
            L.append("  цель " + _fmt(e["target_net_pct"], "%") + " : недостижима в диапазоне цен 0.5-300%")
        else:
            L.append("  цель " + _fmt(e["target_net_pct"], "%") + " net: покупать не дороже "
                     + _fmt(e["max_price_pct"], "%") + " = " + _fmt(e["max_dirty"], " руб.") + " с НКД")
    _ex = [e for e in a["entry"] if e["max_price_pct"] is not None]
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
        L += ["", "ПРЕДУПРЕЖДЕНИЯ"]
        for w in a["warn"]:
            L.append("  ! " + w)
    if a["recovery"]:
        L += ["",
              "СЦЕНАРИИ ДЕФОЛТ (при дистресс-цене полный расчёт выше НЕ базовый)"]
        for r in a["recovery"]:
            be = r["breakeven_default_prob_pct"]
            L.append("  возврат " + _fmt(r["recovery_pct"], "%", 0) + " номинала: результат "
                     + _fmt(r["profit_if_default"], " руб.")
                     + " | безубыточная P(дефолт) "
                     + (_fmt(be, "%", 1) if be is not None else "не ограничивает"))
    L += ["",
          "ДОПУЩЕНИЯ (обязательно к прочтению)",
          "  1. Расчёт предполагает полное исполнение обязательств эмитентом.",
          "  2. НДФЛ " + str(round(a["tax_rate"] * 100)) + "% на купоны и на положительный финрезультат."
          + " Ставка 15% при доходе свыше порога не учтена.",
          "  3. НКД уплаченный показан в стоимости покупки; точный налоговый зачёт зависит от брокера.",
          "  4. Льгота долгосрочного владения (3 года) не применена.",
          "  5. Реинвестирование купонов по ставке XIRR не гарантировано.",
          "  6. Будущие купоны взяты из графика MOEX; при плавающей ставке могут измениться.",
          "  7. Комиссия брокера " + _fmt(a["fee_pct"], "%") + "; депозитарные и иные издержки не учтены.",
          "  8. Это расчёт сценария, а не инвестиционная рекомендация.",
          bar, ""]
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    args = [x for x in sys.argv[1:] if not x.startswith("-")]
    if not args:
        print("usage: python bond_analytics.py ISIN [ISIN ...]")
        sys.exit(0)
    for x in args:
        try:
            print(format_report(analyze(x)))
        except Exception as e:
            print("[ISIN " + x + "] ОШИБКА: " + type(e).__name__ + ": " + str(e)[:120])
