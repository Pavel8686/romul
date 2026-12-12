"""V3.33: патч rl_backtest.py.
1. load_prices(..., limit=10000) — использовать все 1272 дня.
2. Сохранить train_report.json в models/v3.33/.
3. Сохранить модель в models/v3.33/.
Идемпотентно. Бэкап: scripts/rl_backtest.py.bak.v33
"""
import shutil
from pathlib import Path

RB = Path("scripts/rl_backtest.py")
BAK = Path("scripts/rl_backtest.py.bak.v33")

OLD_LOAD = '''    df = load_prices(ticker, "moex", 1000)
'''

NEW_LOAD = '''    # V3.33: используем ВСЕ дни (1272), а не 1000
    df = load_prices(ticker, "moex", 10000)
'''

OLD_TRAIN = '''    agent = DQNAgent()
    print(f"training {episodes} episodes on train...")
    agent.train(train_env, episodes=episodes, verbose=False)
    agent.save(f"models/v3.32/dqn_{ticker.replace('/', '_')}_split.pt")
'''

NEW_TRAIN = '''    agent = DQNAgent()
    print(f"training {episodes} episodes on train...")
    history = agent.train(train_env, episodes=episodes, verbose=False)

    # V3.33: сохраняем модель в models/v3.33/
    out_dir = Path("models/v3.33")
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = out_dir / f"dqn_{ticker.replace('/', '_')}.pt"
    agent.save(model_path)
    print(f"  model saved: {model_path} ({model_path.stat().st_size} B)")

    # V3.33: лучший эпизод из history
    best = max(history, key=lambda h: h["final_equity"]) if history else {}
'''

OLD_PRINT = '''    print(f"\\ntest DQN:   {test_m}")
    print(f"test B&H:   {bh_m}")
    return {"test": test_m, "buy_hold": bh_m, "train_size": len(train_df), "test_size": len(test_df)}
'''

NEW_PRINT = '''    print(f"\\ntest DQN:   {test_m}")
    print(f"test B&H:   {bh_m}")

    # V3.33: train_report.json
    import json
    from datetime import datetime
    report = {
        "version": "v3.33",
        "timestamp": datetime.now().isoformat(),
        "data": {
            "ticker": ticker,
            "total_days": len(df),
            "train_days": len(train_df),
            "test_days": len(test_df),
            "train_start": str(train_df["timestamp"].min().date()),
            "train_end": str(train_df["timestamp"].max().date()),
            "test_start": str(test_df["timestamp"].min().date()),
            "test_end": str(test_df["timestamp"].max().date()),
        },
        "train": {
            "episodes": episodes,
            "best_episode": best.get("episode"),
            "best_equity": float(best.get("final_equity", 0.0)),
            "best_return_pct": float(best.get("total_return", 0.0) * 100),
            "best_sharpe": float(best.get("sharpe", 0.0)),
            "last_epsilon": float(history[-1]["epsilon"]) if history else None,
        },
        "test": {
            "dqn_return_pct": float(test_m["total_return"] * 100),
            "dqn_sharpe": float(test_m["sharpe"]),
            "dqn_max_dd_pct": float(test_m["max_drawdown"] * 100),
            "dqn_final_equity": float(test_m["final_equity"]),
            "bh_return_pct": float(bh_m["total_return"] * 100),
            "bh_sharpe": float(bh_m["sharpe"]),
            "bh_max_dd_pct": float(bh_m["max_drawdown"] * 100),
            "bh_final_equity": float(bh_m["final_equity"]),
            "hold_return_pct": 0.0,
        },
        "verdict": (
            "overfit" if test_m["total_return"] < bh_m["total_return"] * 0.5
            else "honest"
        ),
    }
    report_path = out_dir / "train_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  report saved: {report_path}")
    return {"test": test_m, "buy_hold": bh_m,
            "train_size": len(train_df), "test_size": len(test_df),
            "report": report}
'''

def main():
    if not RB.exists():
        print(f"FAIL: {RB} не найден")
        return 1
    src = RB.read_text(encoding="utf-8")

    if "V3.33" in src and "train_report.json" in src:
        print("OK: патч V3.33 уже применён")
        return 0

    if OLD_LOAD not in src:
        print("FAIL: не нашёл 'load_prices(ticker, \"moex\", 1000)'")
        return 2
    if OLD_TRAIN not in src:
        print("FAIL: не нашёл блок 'agent = DQNAgent() ... agent.save(...)'")
        return 2
    if OLD_PRINT not in src:
        print("FAIL: не нашёл 'print(f\"test DQN...'")
        return 2

    if not BAK.exists():
        shutil.copy2(RB, BAK)
        print(f"Бэкап: {BAK}")

    src = src.replace(OLD_LOAD, NEW_LOAD, 1)
    src = src.replace(OLD_TRAIN, NEW_TRAIN, 1)
    src = src.replace(OLD_PRINT, NEW_PRINT, 1)
    RB.write_text(src, encoding="utf-8")
    print(f"OK: {RB} обновлён (V3.33: limit=10000, train_report.json, models/v3.33/)")
    print("\nПроверка: python -m py_compile .\\scripts\\rl_backtest.py")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())