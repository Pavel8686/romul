"""
V3.32.1: TradingEnv — gym-среда для RL-агента Romul.

Данные: data/finance.db, таблица prices (ticker, price, timestamp).
Действия: 0=BUY, 1=SELL, 2=HOLD.
Состояние: [price_norm, rsi, macd, macd_signal, sma20, ema20, position]
Награда: изменение equity (с учётом комиссии).
"""
from __future__ import annotations

import sys
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import gymnasium as gym
from gymnasium import spaces

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from technical_analysis import TechnicalAnalyzer


DB_PATH = ROOT / "data" / "finance.db"


def load_prices(ticker="USD/RUB", source="moex", limit=1000) -> pd.DataFrame:
    """Читает prices из data/finance.db."""
    conn = sqlite3.connect(str(DB_PATH))
    try:
        df = pd.read_sql_query(
            # v3.33.2: без фильтра source — MOEX + CBR (ЦБ), только price > 0
            "SELECT timestamp, price FROM prices WHERE ticker = ? AND price > 0 "
            "ORDER BY timestamp ASC LIMIT ?",
            conn, params=(ticker, limit),
        )
    finally:
        conn.close()
    if df.empty:
        # fallback: без source
        conn = sqlite3.connect(str(DB_PATH))
        try:
            df = pd.read_sql_query(
                "SELECT timestamp, price FROM prices WHERE ticker = ? "
                "ORDER BY timestamp ASC LIMIT ?",
                conn, params=(ticker, limit),
            )
        finally:
            conn.close()
    # v3.33.2b: ISO8601 — парсит и с микросекундами, и без
    df["timestamp"] = pd.to_datetime(df["timestamp"], format="ISO8601", errors="coerce")
    df = df.dropna(subset=["timestamp"]).reset_index(drop=True)
    df = df.sort_values("timestamp").reset_index(drop=True)
    # V3.33: фильтр битых записей MOEX (price=0, 428 дней за 2024-06..2025-XX)
    before = len(df)
    df = df[df["price"] > 0].reset_index(drop=True)
    dropped = before - len(df)
    if dropped > 0:
        print(f"  [trading_env] отфильтровано {dropped} битых записей (price<=0)")
    return df


class TradingEnv(gym.Env):
    metadata = {"render_modes": ["human"]}

    def __init__(self, df: pd.DataFrame, window: int = 20,
                 commission: float = 0.001, initial_cash: float = 1000.0,
                 reward_mode: str = "equity"):
        super().__init__()
        self.df = df.reset_index(drop=True)
        self.window = window
        self.commission = commission
        self.initial_cash = initial_cash
        self.reward_mode = reward_mode

        # Индикаторы считаем один раз на всём ряду
        prices = self.df["price"].astype(float)
        ta = TechnicalAnalyzer()
        self.rsi = ta.rsi(prices, window=14).fillna(50.0).values
        macd_line, signal_line, _macd_hist = ta.macd(prices)
        self.macd = macd_line.fillna(0.0).values
        self.macd_signal = signal_line.fillna(0.0).values
        self.sma20 = ta.sma(prices, 20).fillna(prices.iloc[0]).values
        self.ema20 = ta.ema(prices, 20).fillna(prices.iloc[0]).values
        self.price = prices.values

        # Нормировочные константы (для стабильности)
        self.price0 = float(prices.iloc[0])
        self.price_std = float(prices.std()) or 1.0

        self.n_steps = len(self.price)
        self.action_space = spaces.Discrete(3)
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(7,), dtype=np.float32
        )

        self.reset()

    # ---- внутренние помощники -------------------------------------------

    def _obs(self) -> np.ndarray:
        t = self.t
        pos = float(self.position)  # 1.0 = long, 0.0 = flat
        price_norm = (self.price[t] - self.price0) / self.price_std
        return np.array([
            price_norm,
            (self.rsi[t] - 50.0) / 50.0,
            self.macd[t] / self.price_std,
            self.macd_signal[t] / self.price_std,
            (self.sma20[t] - self.price0) / self.price_std,
            (self.ema20[t] - self.price0) / self.price_std,
            pos,
        ], dtype=np.float32)

    def _equity(self, t: int) -> float:
        return self.cash + self.shares * self.price[t]

    # ---- gym API -------------------------------------------------------

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.t = self.window
        self.cash = float(self.initial_cash)
        self.shares = 0.0
        self.position = 0  # 0=flat, 1=long
        self.equity_curve = [self.cash]
        return self._obs(), {"equity": self.cash, "step": self.t}

    def step(self, action: int):
        if self.t >= self.n_steps - 1:
            return np.zeros(7, dtype=np.float32), 0.0, True, False, {
                'equity': self._equity(self.n_steps - 1),
                'step': self.t,
            }
        t = self.t
        price = float(self.price[t])
        prev_equity = self._equity(t)

        # действие
        if action == 0:  # BUY
            if self.shares == 0 and self.cash > 0:
                # купить на весь кэш
                invest = self.cash / (1 + self.commission)  # v3.32.1-fix
                lots = invest / price
                cost = lots * price * (1 + self.commission)
                if cost <= self.cash:
                    self.shares = lots
                    self.cash -= cost
                    self.position = 1
        elif action == 1:  # SELL
            if self.shares > 0:
                proceeds = self.shares * price * (1 - self.commission)
                self.cash += proceeds
                self.shares = 0.0
                self.position = 0

        # переход
        self.t += 1
        terminated = self.t >= self.n_steps
        truncated = False

        new_price = float(self.price[min(self.t, self.n_steps - 1)])
        cur_equity = self.cash + self.shares * new_price
        self.equity_curve.append(cur_equity)

        if self.reward_mode == "equity":
            reward = (cur_equity - prev_equity) / max(self.initial_cash, 1e-9)
        elif self.reward_mode == "log_return":
            reward = float(np.log(max(cur_equity, 1e-9) / max(prev_equity, 1e-9)))
        else:
            reward = 0.0

        obs = self._obs() if not terminated else np.zeros(7, dtype=np.float32)
        info = {
            "equity": cur_equity,
            "cash": self.cash,
            "shares": self.shares,
            "price": new_price,
            "step": self.t,
        }
        return obs, float(reward), terminated, truncated, info

    def render(self):
        t = min(self.t, self.n_steps - 1)
        eq = self.cash + self.shares * self.price[t]
        print(f"[t={t}/{self.n_steps}] price={self.price[t]:.4f} "
              f"cash={self.cash:.2f} shares={self.shares:.4f} "
              f"equity={eq:.2f} position={self.position}")

    # ---- метрики --------------------------------------------------------

    def metrics(self) -> dict:
        eq = np.array(self.equity_curve, dtype=float)
        rets = np.diff(eq) / np.maximum(eq[:-1], 1e-9)
        if len(rets) == 0 or rets.std() == 0:
            sharpe = 0.0
        else:
            sharpe = float(rets.mean() / rets.std() * np.sqrt(252))
        peak = np.maximum.accumulate(eq)
        dd = (eq - peak) / np.maximum(peak, 1e-9)
        max_dd = float(dd.min())
        total_return = float((eq[-1] - eq[0]) / max(eq[0], 1e-9))
        return {
            "total_return": round(total_return, 4),
            "sharpe": round(sharpe, 3),
            "max_drawdown": round(max_dd, 4),
            "final_equity": round(float(eq[-1]), 2),
            "steps": len(eq) - 1,
        }


if __name__ == "__main__":
    df = load_prices("USD/RUB", "moex", limit=1000)
    print(f"rows: {len(df)}, {df['timestamp'].min().date()} .. {df['timestamp'].max().date()}")
    env = TradingEnv(df)
    obs, info = env.reset()
    print("obs:", obs)
    print("info:", info)
    # 30 случайных шагов
    import random
    random.seed(0)
    for _ in range(30):
        a = random.randint(0, 2)
        obs, r, term, trunc, info = env.step(a)
        if term:
            break
    env.render()
    print("metrics:", env.metrics())
