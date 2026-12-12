from pathlib import Path

P = Path("scripts/trading_env.py")
src = P.read_text(encoding="utf-8")

OLD = "        macd_line, signal_line = ta.macd(prices)\n"
NEW = "        macd_line, signal_line, _macd_hist = ta.macd(prices)\n"

if OLD not in src:
    print("NOT FOUND macd unpack")
    raise SystemExit(1)
src = src.replace(OLD, NEW, 1)
P.write_text(src, encoding="utf-8")
print("PATCH APPLIED")
