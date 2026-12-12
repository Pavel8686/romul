from pathlib import Path
P = Path("scripts/router.py")
src = P.read_text(encoding="utf-8")

OLD = '    "форекс", "forex",\n'
NEW = '    "форекс", "forex", "capm", "apt", "portfolio", "beta", "alpha",\n    "sharpe", "treynor", "jensen", "diversification", "диверсификац",\n'

if OLD not in src:
    print("NOT FOUND marker")
    raise SystemExit(1)
P.write_text(src.replace(OLD, NEW, 1), encoding="utf-8")
print("PATCH APPLIED")

# Также добавим в SHORT_ABBR (capm, apt — короткие аббревиатуры)
if "SHORT_ABBR" in src and '"capm"' not in src:
    src2 = P.read_text(encoding="utf-8")
    old2 = 'SHORT_ABBR = {"rsi", "macd", "ema", "sma", "atr", "adx", "cci", "obv"}'
    new2 = 'SHORT_ABBR = {"rsi", "macd", "ema", "sma", "atr", "adx", "cci", "obv", "capm", "apt"}'
    if old2 in src2:
        P.write_text(src2.replace(old2, new2, 1), encoding="utf-8")
        print("SHORT_ABBR updated")
