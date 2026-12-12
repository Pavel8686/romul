import sys
sys.path.insert(0, "scripts")
from trading_env import load_prices, TradingEnv
from rl_agent import DQNAgent

df = load_prices("USD/RUB", "moex", 1000)
env = TradingEnv(df)
agent = DQNAgent()

print("=== training 300 episodes ===")
hist = agent.train(env, episodes=300, verbose=True)

# ?????? ??????
best = max(hist, key=lambda h: h["final_equity"])
print(f"\nbest ep {best['episode']}: eq {best['final_equity']:.2f} "
      f"ret {best['total_return']:+.3f} sharpe {best['sharpe']:+.2f}")

# ?????????
p = agent.save("models/v3.32/dqn_usd_rub.pt")
print(f"saved: {p} ({p.stat().st_size} bytes)")

# backtest ?????? ?????? (?????, epsilon=0)
env2 = TradingEnv(df)
state, _ = env2.reset()
done = False
while not done:
    a = agent.act(state, epsilon=0.0)
    state, r, term, trunc, info = env2.step(a)
    done = term or trunc
print("backtest (greedy):", env2.metrics())
