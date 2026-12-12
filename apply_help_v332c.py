from pathlib import Path

P = Path("scripts/chat.py")
src = P.read_text(encoding="utf-8")

lines = src.splitlines(keepends=True)
out = []
inserted = False
for line in lines:
    if not inserted and "/adapters train|check|stats" in line:
        indent = line[:len(line) - len(line.lstrip())]
        out.append(indent + "/advise [ticker]             ? RL-????????: rule-based + DQN (V3.32)\n")
        out.append(indent + "/rl train|backtest|status    ? DQN: ????????/???????/?????? (V3.32)\n")
        inserted = True
    out.append(line)

if not inserted:
    print("NOT FOUND /adapters line")
    raise SystemExit(1)

P.write_text("".join(out), encoding="utf-8")
print("HELP PATCHED")
