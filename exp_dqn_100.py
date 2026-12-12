import sys
sys.path.insert(0, "scripts")
from trading_env import load_prices, TradingEnv
from rl_agent import DQNAgent
from rl_backtest import split_df

df = load_prices("USD/RUB", "moex", 1000)
train_df, test_df = split_df(df, 0.7)
train_env = TradingEnv(train_df, reward_mode="log_return")
test_env = TradingEnv(test_df, reward_mode="log_return")
agent = DQNAgent()
print("training 100 episodes (log_return, dropout=0.2)...")
agent.train(train_env, episodes=100, verbose=False)

state, _ = test_env.reset()
done = False
while not done:
    a = agent.act(state, epsilon=0.0)
    state, r, term, trunc, info = test_env.step(a)
    done = term or trunc
print("test DQN:", test_env.metrics())

bh = TradingEnv(test_df)
state, _ = bh.reset(); bh.step(0)
done = False
while not done:
    state, r, term, trunc, info = bh.step(2)
    done = term or trunc
print("test B&H:", bh.metrics())
