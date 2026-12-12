from pathlib import Path

P = Path("scripts/chat.py")
src = P.read_text(encoding="utf-8")

OLD = '  /adapters train|check|stats  ? LoRA-???????? (+ check --dry-run) (V3.22)\n'
NEW = (
    '  /advise [ticker]             ? RL-????????: rule-based + DQN (V3.32)\n'
    '  /rl train|backtest|status    ? DQN: ????????/???????/?????? (V3.32)\n'
    '  /adapters train|check|stats  ? LoRA-???????? (+ check --dry-run) (V3.22)\n'
)
if OLD not in src:
    print("NOT FOUND /adapters line")
    raise SystemExit(1)
src = src.replace(OLD, NEW, 1)
P.write_text(src, encoding="utf-8")
print("HELP PATCHED")
