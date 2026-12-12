import sys
sys.path.insert(0, "scripts")
from trading_env import load_prices, TradingEnv

df = load_prices("USD/RUB", "moex", 1000)

# baseline 1: всегда HOLD
env = TradingEnv(df)
env.reset()
done = False
while not done:
    _, _, done, _, _ = env.step(2)
print("HOLD metrics:", env.metrics())

# baseline 2: купить на старте и держать
env = TradingEnv(df)
env.reset()
_, _, done, _, _ = env.step(0)  # BUY
while not done:
    _, _, done, _, _ = env.step(2)  # HOLD
print("BUY&HOLD metrics:", env.metrics())

# baseline 3: BUY при RSI<30, SELL при RSI>70, иначе HOLD
env = TradingEnv(df)
env.reset()
done = False
while not done:
    rsi = env.rsi[env.t]
    if rsi < 30 and env.position == 0:
        a = 0
    elif rsi > 70 and env.position == 1:
        a = 1
    else:
        a = 2
    _, _, done, _, _ = env.step(a)
print("RSI strategy metrics:", env.metrics())
