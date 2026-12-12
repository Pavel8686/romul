from pathlib import Path

P = Path("scripts/chat.py")
src = P.read_text(encoding="utf-8")

# Заменить обе строки на корректные
OLD1 = "/advise [ticker]             ? RL-????????: rule-based + DQN (V3.32)"
NEW1 = "/advise [ticker]             \u2014 RL-\u0441\u043e\u0432\u0435\u0442\u043d\u0438\u043a: rule-based + DQN (V3.32)"

OLD2 = "/rl train|backtest|status    ? DQN: ????????/???????/?????? (V3.32)"
NEW2 = "/rl train|backtest|status    \u2014 DQN: \u043e\u0431\u0443\u0447\u0435\u043d\u0438\u0435/\u0431\u044d\u043a\u0442\u0435\u0441\u0442/\u0441\u0442\u0430\u0442\u0443\u0441 (V3.32)"

changed = 0
if OLD1 in src:
    src = src.replace(OLD1, NEW1, 1)
    changed += 1
if OLD2 in src:
    src = src.replace(OLD2, NEW2, 1)
    changed += 1

P.write_text(src, encoding="utf-8")
print(f"FIXED {changed} lines")
