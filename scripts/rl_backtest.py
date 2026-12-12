"""
V3.32.4: backtest ? train/test split ??? DQN.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from trading_env import load_prices, TradingEnv
from rl_agent import DQNAgent


def split_df(df, train_ratio=0.7):
    n = len(df)
    cut = int(n * train_ratio)
    return df.iloc[:cut].reset_index(drop=True), df.iloc[cut:].reset_index(drop=True)


def run_backtest(ticker="USD/RUB", episodes=300, train_ratio=0.7):
    # V3.33: используем ВСЕ дни (1272), а не 1000
    df = load_prices(ticker, "moex", 10000)
    train_df, test_df = split_df(df, train_ratio)
    print(f"train: {len(train_df)} rows ({train_df['timestamp'].min().date()} .. {train_df['timestamp'].max().date()})")
    print(f"test:  {len(test_df)} rows ({test_df['timestamp'].min().date()} .. {test_df['timestamp'].max().date()})")

    train_env = TradingEnv(train_df)
    test_env = TradingEnv(test_df)

    agent = DQNAgent()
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

    # ?????? ?? test (greedy)
    state, _ = test_env.reset()
    done = False
    while not done:
        a = agent.act(state, epsilon=0.0)
        state, r, term, trunc, info = test_env.step(a)
        done = term or trunc
    test_m = test_env.metrics()

    # baseline ?? test: BUY&HOLD
    bh_env = TradingEnv(test_df)
    state, _ = bh_env.reset()
    bh_env.step(0)
    done = False
    while not done:
        state, r, term, trunc, info = bh_env.step(2)
        done = term or trunc
    bh_m = bh_env.metrics()

    print(f"\ntest DQN:   {test_m}")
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


if __name__ == "__main__":
    ticker = sys.argv[1] if len(sys.argv) > 1 else "USD/RUB"
    episodes = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    run_backtest(ticker, episodes)
