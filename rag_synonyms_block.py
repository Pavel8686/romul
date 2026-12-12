# v3.31.3-hotfix: словарь аббревиатур — расширяем запрос полными названиями,
# чтобы эмбеддинг/BM25 находили чанки, где аббревиатура не встречается.
QUERY_SYNONYMS = {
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


def _expand_query(text: str) -> str:
    """v3.31.3-hotfix: расширяем аббревиатуры полными названиями."""
    if not text:
        return text
    low = text.lower()
    add = []
    for abbr, full in QUERY_SYNONYMS.items():
        if abbr in low and full.lower() not in low:
            add.append(full)
    if add:
        return text + " " + " ".join(add)
    return text


