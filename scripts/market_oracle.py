"""MarketOracle: deterministic verification for securities math. ASCII-only."""
import json, random, math

MARKER = "\n###ORACLE###"

def _total_return_net(p0, p1, div, tax, fee):
    return ((p1 - p0) * (1.0 - tax) + div * (1.0 - tax) - fee) / p0

def _div_yield(p0, div):
    return div / p0

def _cagr(v0, v1, years):
    return (v1 / v0) ** (1.0 / years) - 1.0

def _bond_price(face, coupon_rate, ytm, years, freq):
    c = face * coupon_rate / freq
    n = int(round(years * freq))
    y = ytm / freq
    return sum(c / (1.0 + y) ** t for t in range(1, n + 1)) + face / (1.0 + y) ** n

def _bond_dirty_price(face, price_pct, nkd):
    """Total purchase price per bond in rubles."""
    return face * price_pct / 100.0 + nkd


def _bond_coupon_tax(coupons_gross, tax):
    """Personal income tax on total coupon flow."""
    return max(coupons_gross, 0.0) * tax


def _bond_net_profit(face, price_pct, nkd, coupons_gross, redemption, tax, fee_pct):
    """Net profit to maturity. Tax applied separately to coupons and to capital gain."""
    clean = face * price_pct / 100.0
    fee = clean * fee_pct / 100.0
    dirty = clean + nkd + fee
    tax_cp = max(coupons_gross, 0.0) * tax
    gain = redemption - clean
    tax_gain = max(gain, 0.0) * tax
    return (coupons_gross - tax_cp) + redemption - tax_gain - dirty


def _bond_price_for_yield(face, nkd, coupons_gross, redemption, tax, target_net):
    """Max clean price in % of face so that net_profit / dirty_price == target_net.
    Simple yield, no reinvestment, no fee. Assumes redemption >= clean.
    """
    if target_net <= 0:
        return None
    net_coupons = coupons_gross - max(coupons_gross, 0.0) * tax
    denom = 1.0 + target_net - tax
    if denom <= 0:
        return None
    dirty = (net_coupons + redemption * (1.0 - tax) - nkd * tax) / denom
    clean = dirty - nkd
    if clean <= 0 or clean > redemption:
        return None
    return clean / face * 100.0


def _breakeven_default_prob(face, price_pct, nkd, coupons_gross, redemption, tax, recovery):
    """Probability p such that p*profit_default + (1-p)*profit_ok == 0."""
    clean = face * price_pct / 100.0
    dirty = clean + nkd
    tax_cp = max(coupons_gross, 0.0) * tax
    tax_gain_ok = max(redemption - clean, 0.0) * tax
    profit_ok = (coupons_gross - tax_cp) + redemption - tax_gain_ok - dirty
    recovered = recovery * redemption
    tax_gain_def = max(recovered - clean, 0.0) * tax
    profit_def = recovered - tax_gain_def - dirty
    if profit_ok <= 0:
        return None
    if profit_def >= 0:
        return 0.0
    return profit_ok / (profit_ok - profit_def)


def _bond_xirr_simple(d0, a0, d1, a1, d2, a2):
    """IRR r solving a0 + a1/(1+r)**d1 + a2/(1+r)**d2 == 0 by bisection."""
    def npv(r):
        return a0 + a1 / ((1.0 + r) ** d1) + a2 / ((1.0 + r) ** d2)
    lo, hi = -0.9999, 10.0
    flo, fhi = npv(lo), npv(hi)
    tries = 0
    while flo * fhi > 0 and tries < 10:
        hi *= 5.0
        fhi = npv(hi)
        tries += 1
    if flo * fhi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2.0
        fm = npv(mid)
        if flo * fm <= 0:
            hi = mid
        else:
            lo = mid
            flo = fm
    return (lo + hi) / 2.0


class MarketOracle:
    MARKER = MARKER
    SPECS = {
     "total_return_net": {
      "params": ["p0","p1","div","tax","fee"],
      "ranges": {"p0":(4000,8000),"p1":(3500,9000),"div":(100,900),"tax":(0.13,0.13),"fee":(0,30)},
      "ref": _total_return_net, "tol": 1e-9,
      "question": ("Write a Python function total_return_net(p0, p1, div, tax, fee) returning "
                   "((p1 - p0) * (1 - tax) + div * (1 - tax) - fee) / p0."),
     },
     "dividend_yield": {
      "params": ["p0","div"],
      "ranges": {"p0":(4000,8000),"div":(100,900)},
      "ref": _div_yield, "tol": 1e-9,
      "question": "Write a Python function dividend_yield(p0, div) returning div / p0.",
     },
     "cagr": {
      "params": ["v0","v1","years"],
      "ranges": {"v0":(100000,500000),"v1":(120000,900000),"years":(1,10)},
      "ref": _cagr, "tol": 1e-9,
      "question": ("Write a Python function cagr(v0, v1, years) returning "
                   "(v1 / v0) ** (1 / years) - 1."),
     },
     "bond_price": {
      "params": ["face","coupon_rate","ytm","years","freq"],
      "ranges": {"face":(1000,1000),"coupon_rate":(0.05,0.16),"ytm":(0.06,0.20),"years":(1,10),"freq":(2,2)},
      "ref": _bond_price, "tol": 1e-6,
      "question": ("Write a Python function bond_price(face, coupon_rate, ytm, years, freq). "
                   "coupon = face * coupon_rate / freq; y = ytm / freq; n = round(years * freq); "
                   "return sum(coupon / (1 + y) ** t for t in 1..n) + face / (1 + y) ** n."),
     },
     "bond_dirty_price": {
      "params": ["face","price_pct","nkd"],
      "ranges": {"face":(1000,1000),"price_pct":(50.0,110.0),"nkd":(0.0,50.0)},
      "ref": _bond_dirty_price, "tol": 1e-6,
      "question": ("Write a Python function bond_dirty_price(face, price_pct, nkd) returning "
                   "face * price_pct / 100 + nkd. This is the total purchase price per bond in rubles."),
     },
     "bond_coupon_tax": {
      "params": ["coupons_gross","tax"],
      "ranges": {"coupons_gross":(0.0,500.0),"tax":(0.13,0.13)},
      "ref": _bond_coupon_tax, "tol": 1e-9,
      "question": ("Write a Python function bond_coupon_tax(coupons_gross, tax) returning "
                   "max(coupons_gross, 0) * tax."),
     },
     "bond_net_profit": {
      "params": ["face","price_pct","nkd","coupons_gross","redemption","tax","fee_pct"],
      "ranges": {"face":(1000,1000),"price_pct":(60.0,110.0),"nkd":(0.0,40.0),
                 "coupons_gross":(0.0,500.0),"redemption":(1000.0,1000.0),
                 "tax":(0.13,0.13),"fee_pct":(0.0,0.3)},
      "ref": _bond_net_profit, "tol": 1e-6,
      "question": ("Write a Python function bond_net_profit(face, price_pct, nkd, coupons_gross, "
                   "redemption, tax, fee_pct). clean = face*price_pct/100; fee = clean*fee_pct/100; "
                   "dirty = clean+nkd+fee; tax_cp = max(coupons_gross,0)*tax; gain = redemption-clean; "
                   "tax_gain = max(gain,0)*tax; "
                   "return (coupons_gross - tax_cp) + redemption - tax_gain - dirty."),
     },
     "bond_price_for_yield": {
      "params": ["face","nkd","coupons_gross","redemption","tax","target_net"],
      "ranges": {"face":(1000,1000),"nkd":(0.0,40.0),"coupons_gross":(0.0,200.0),
                 "redemption":(1000.0,1000.0),"tax":(0.13,0.13),"target_net":(0.20,0.45)},
      "ref": _bond_price_for_yield, "tol": 1e-6,
      "question": ("Write a Python function bond_price_for_yield(face, nkd, coupons_gross, redemption, "
                   "tax, target_net) returning the MAXIMUM clean price in percent of face such that "
                   "net_profit / dirty_price == target_net. Simple yield, no reinvestment, no fee, "
                   "assume redemption >= clean. net_coupons = coupons_gross*(1-tax); "
                   "dirty = (net_coupons + redemption*(1-tax) - nkd*tax) / (1 + target_net - tax); "
                   "clean = dirty - nkd; return clean/face*100."),
     },
     "breakeven_default_prob": {
      "params": ["face","price_pct","nkd","coupons_gross","redemption","tax","recovery"],
      "ranges": {"face":(1000,1000),"price_pct":(50.0,95.0),"nkd":(0.0,25.0),
                 "coupons_gross":(20.0,200.0),"redemption":(1000.0,1000.0),
                 "tax":(0.13,0.13),"recovery":(0.3,0.8)},
      "ref": _breakeven_default_prob, "tol": 1e-6,
      "question": ("Write a Python function breakeven_default_prob(face, price_pct, nkd, coupons_gross, "
                   "redemption, tax, recovery) returning p in [0,1] with "
                   "p*profit_default + (1-p)*profit_ok == 0. clean = face*price_pct/100; dirty = clean+nkd; "
                   "profit_ok = coupons_gross*(1-tax) + redemption - max(redemption-clean,0)*tax - dirty; "
                   "recovered = recovery*redemption; "
                   "profit_default = recovered - max(recovered-clean,0)*tax - dirty; "
                   "if profit_ok <= 0 return None; if profit_default >= 0 return 0.0; "
                   "else return profit_ok/(profit_ok-profit_default)."),
     },
     "bond_xirr_simple": {
      "params": ["d0","a0","d1","a1","d2","a2"],
      "ranges": {"d0":(0.0,0.0),"a0":(-1000.0,-100.0),"d1":(0.2,0.9),"a1":(50.0,400.0),
                 "d2":(1.0,3.0),"a2":(900.0,1100.0)},
      "ref": _bond_xirr_simple, "tol": 1e-4,
      "question": ("Write a Python function bond_xirr_simple(d0, a0, d1, a1, d2, a2) returning the IRR r "
                   "that solves a0 + a1/(1+r)**d1 + a2/(1+r)**d2 == 0, where d are years from t0. "
                   "Use bisection starting from [-0.9999, 10] and expand the upper bound if needed."),
     },
}

    def kinds(self):
        """List of available task kinds."""
        return list(self.SPECS.keys())

    def generate_task(self, kind, seed=None):
        rnd = random.Random(seed)
        sp = self.SPECS[kind]
        vals = []
        for k in sp["params"]:
            lo, hi = sp["ranges"][k]
            vals.append(round(rnd.uniform(lo, hi), 4) if isinstance(lo, float) else rnd.randint(int(lo), int(hi)))
        exp = sp["ref"](*vals)
        payload = {"type":"market","kind":kind,"params":sp["params"],"values":vals,"answer":exp}
        return {"kind":kind,"text":sp["question"] + MARKER + json.dumps(payload),
                "values":vals,"expected":exp}

    def parse_task(self, text):
        if MARKER not in text: return None
        try: return json.loads(text.split(MARKER)[1].strip().splitlines()[0])
        except Exception: return None

    def make_test_code(self, kind, payload):
        sp = self.SPECS[kind]
        return "\n".join([
          "import math",
          "TOL=%r" % sp["tol"],
          "CASES=%r" % [(payload["values"], payload["answer"])],
          "def test_%s():" % kind,
          "    for args, exp in CASES:",
          "        got = %s(*args)" % kind,
          "        assert isinstance(got,(int,float)), 'must be numeric'",
          "        assert math.isfinite(got), 'must be finite'",
          "        assert abs(got-exp) <= TOL*max(1.0,abs(exp)), (args,got,exp)",
        ])

if __name__ == "__main__":
    mo = MarketOracle()
    for k in mo.SPECS:
        t = mo.generate_task(k, seed=42)
        p = mo.parse_task(t["text"])
        print("%-18s expected=%.8f params=%s" % (k, p["answer"], p["values"]))
        print("   Q:", mo.SPECS[k]["question"][:70])
