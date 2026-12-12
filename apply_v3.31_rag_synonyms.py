from pathlib import Path

P = Path("scripts/rag.py")
src = P.read_text(encoding="utf-8")

# 1) Добавляем словарь QUERY_SYNONYMS в начало модуля (после импортов)
MARKER_IMPORTS = "log = logging.getLogger(__name__)"
if MARKER_IMPORTS not in src:
    print("NOT FOUND: log = logging.getLogger(__name__)")
    raise SystemExit(1)

SYNONYMS_BLOCK = '''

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

'''
if "QUERY_SYNONYMS" not in src:
    src = src.replace(MARKER_IMPORTS, MARKER_IMPORTS + SYNONYMS_BLOCK, 1)
    print("QUERY_SYNONYMS + _expand_query added")
else:
    print("QUERY_SYNONYMS already present")

# 2) Найти метод answer() и расширить входной query
MARKER_DEF_ANSWER = "def answer(self, question"
idx = src.find(MARKER_DEF_ANSWER)
if idx < 0:
    print("NOT FOUND: def answer(self, question")
    raise SystemExit(1)

# Вставить расширение в начале тела answer: ищем первую строку после docstring
# Проще: ищем '"""' дважды после idx, вставляем после второго
start = idx
q1 = src.find('"""', start)
q2 = src.find('"""', q1 + 3)
if q1 < 0 or q2 < 0:
    print("NOT FOUND docstring in answer()")
    raise SystemExit(1)

# Позиция вставки — сразу после закрывающего """ докстринга
insert_pos = q2 + 3
# Проверяем, что там уже нет _expand_query
tail = src[insert_pos:insert_pos + 500]
if "_expand_query" in tail:
    print("answer() already uses _expand_query")
else:
    snip = (
        "\n        # v3.31.3-hotfix: расширяем аббревиатуры в вопросе перед поиском\n"
        "        question = _expand_query(question)\n"
    )
    src = src[:insert_pos] + snip + src[insert_pos:]
    print("answer() patched with _expand_query")

P.write_text(src, encoding="utf-8")
print("PATCH APPLIED")
