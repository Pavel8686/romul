from pathlib import Path

P = Path("scripts/chat.py")
src = P.read_text(encoding="utf-8")

MARKER = '        elif cmd == "/daemon":\n'
if MARKER not in src:
    print("NOT FOUND /daemon marker")
    raise SystemExit(1)

NEW_BLOCK = (
    '        # V3.32.4: /advise ? /rl\n'
    '        elif cmd == "/advise":\n'
    '            try:\n'
    '                from financial_advisor_rl import FinancialAdvisorRL\n'
    '                ticker = args[0] if args else "USD/RUB"\n'
    '                adv = FinancialAdvisorRL(ticker=ticker)\n'
    '                res = adv.advise(" ".join(args[1:]) if len(args) > 1 else "")\n'
    '                print(adv.format_advice(res))\n'
    '            except Exception as e:\n'
    '                print(f"  ERROR: {e}")\n'
    '\n'
    '        elif cmd == "/rl":\n'
    '            sub = args[0].lower() if args else "status"\n'
    '            if sub == "train":\n'
    '                try:\n'
    '                    from trading_env import load_prices, TradingEnv\n'
    '                    from rl_agent import DQNAgent\n'
    '                    df = load_prices("USD/RUB", "moex", 1000)\n'
    '                    env = TradingEnv(df)\n'
    '                    agent = DQNAgent()\n'
    '                    n = int(args[1]) if len(args) > 1 else 300\n'
    '                    print(f"  Training DQN: {n} episodes...")\n'
    '                    agent.train(env, episodes=n)\n'
    '                    agent.save("models/v3.32/dqn_usd_rub.pt")\n'
    '                    print("  OK: DQN trained -> models/v3.32/dqn_usd_rub.pt")\n'
    '                except Exception as e:\n'
    '                    print(f"  ERROR: {e}")\n'
    '            elif sub == "backtest":\n'
    '                try:\n'
    '                    from rl_backtest import run_backtest\n'
    '                    n = int(args[1]) if len(args) > 1 else 100\n'
    '                    res = run_backtest("USD/RUB", n)\n'
    '                    print(res)\n'
    '                except Exception as e:\n'
    '                    print(f"  ERROR: {e}")\n'
    '            elif sub == "status":\n'
    '                from pathlib import Path as _P\n'
    '                p = _P("models/v3.32/dqn_usd_rub.pt")\n'
    '                if p.exists():\n'
    '                    print(f"  DQN model: {p} ({p.stat().st_size} bytes)")\n'
    '                else:\n'
    '                    print("  DQN model: not found (run /rl train)")\n'
    '            else:\n'
    '                print("  Usage: /rl train [N] | /rl backtest [N] | /rl status")\n'
    '\n'
)

src = src.replace(MARKER, NEW_BLOCK + MARKER, 1)
P.write_text(src, encoding="utf-8")
print("PATCH APPLIED")
