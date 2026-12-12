from pathlib import Path
P = Path("scripts/router.py")
src = P.read_text(encoding="utf-8")

MARKER = "# v3.31.1: forex/indicators\n"
INSERT = '    "capm", "apt", "beta", "alpha", "sharpe", "treynor", "jensen",\n    "portfolio", "diversification", "диверсификац",\n'

if MARKER not in src:
    print("NOT FOUND marker")
    raise SystemExit(1)
if '"capm"' in src:
    print("ALREADY has capm")
    raise SystemExit(0)

src = src.replace(MARKER, MARKER + INSERT, 1)

old2 = 'SHORT_ABBR = {"rsi", "macd", "ema", "sma", "atr", "adx", "cci", "obv"}'
new2 = 'SHORT_ABBR = {"rsi", "macd", "ema", "sma", "atr", "adx", "cci", "obv", "capm", "apt"}'
if old2 in src:
    src = src.replace(old2, new2, 1)
    print("SHORT_ABBR updated")

P.write_text(src, encoding="utf-8")
print("PATCH APPLIED")
