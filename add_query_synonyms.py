from pathlib import Path
P = Path("scripts/rag.py")
src = P.read_text(encoding="utf-8")

if "QUERY_SYNONYMS = {" in src:
    print("QUERY_SYNONYMS already defined")
    raise SystemExit(0)

MARKER = "def _expand_abbr(text: str) -> str:"
if MARKER not in src:
    print("NOT FOUND: def _expand_abbr")
    raise SystemExit(1)

BLOCK = '''QUERY_SYNONYMS = {
    "capm": "Capital Asset Pricing Model",
    "apt": "Arbitrage Pricing Theory",
    "rsi": "Relative Strength Index индекс относительной силы",
    "macd": "Moving Average Convergence Divergence",
    "atr": "Average True Range",
    "bollinger": "Bollinger Bands полосы Боллинджера",
    "ema": "Exponential Moving Average",
    "sma": "Simple Moving Average",
    "adx": "Average Directional Index",
    "cci": "Commodity Channel Index",
    "obv": "On Balance Volume",
    "sharpe": "Sharpe ratio коэффициент Шарпа",
    "treynor": "Treynor ratio",
    "jensen": "Jensen alpha",
    "var": "Value at Risk",
    "es": "Expected Shortfall",
}


'''

src = src.replace(MARKER, BLOCK + MARKER, 1)
P.write_text(src, encoding="utf-8")
print("QUERY_SYNONYMS inserted")
