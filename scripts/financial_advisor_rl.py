"""
V3.32.3: FinancialAdvisor ? rule-based (RSI/MACD/SMA) + DQN ??? second opinion.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from trading_env import load_prices, TradingEnv
from rl_agent import DQNAgent


class FinancialAdvisorRL:
    def __init__(self, model_path="models/v3.32/dqn_usd_rub.pt", ticker="USD/RUB"):
        self.ticker = ticker
        self.df = load_prices(ticker, "moex", 1000)
        self.env = TradingEnv(self.df)
        self.agent = DQNAgent()
        mp = Path(model_path)
        if mp.exists():
            self.agent.load(mp)
            self.loaded = True
        else:
            self.loaded = False

    def _rule_signal(self, rsi, macd, macd_sig, price, sma20):
        """Rule-based ???????????? ?? ???????????."""
        score = 0
        if rsi < 30:
            score += 2
        elif rsi > 70:
            score -= 2
        if macd > macd_sig:
            score += 1
        else:
            score -= 1
        if price > sma20:
            score += 1
        else:
            score -= 1
        if score >= 2:
            return "BUY", score
        elif score <= -2:
            return "SELL", score
        return "HOLD", score

    def advise(self, question: str = "") -> dict:
        state, _ = self.env.reset()

        # --- DQN: ?????? ?? ??????? ? ?????????? ????????? ???????? ---
        done = False
        last_action = 2
        dqn_actions = {0: 0, 1: 0, 2: 0}
        while not done:
            a = self.agent.act(state, epsilon=0.0)
            dqn_actions[a] += 1
            last_action = a
            state, r, term, trunc, info = self.env.step(a)
            done = term or trunc
        m = self.env.metrics()
        dqn_action_name = {0: "BUY", 1: "SELL", 2: "HOLD"}[last_action]

        # --- ??????? ?????????? ---
        t = min(self.env.t, self.env.n_steps - 1)
        rsi = float(self.env.rsi[t])
        macd = float(self.env.macd[t])
        macd_sig = float(self.env.macd_signal[t])
        price = float(self.env.price[t])
        sma20 = float(self.env.sma20[t])

        rule_action, rule_score = self._rule_signal(rsi, macd, macd_sig, price, sma20)

        # --- ??????????????? ---
        if rule_action == dqn_action_name:
            agreement = "????????"
        elif dqn_action_name == "HOLD":
            agreement = "DQN ????????? (HOLD), ??????? ??????????? " + rule_action
        else:
            agreement = f"???????????: ??????? {rule_action}, DQN {dqn_action_name}"

        reasons = [
            f"RSI={rsi:.1f} " + ("(?????????? ? BUY)" if rsi < 30 else "(?????????? ? SELL)" if rsi > 70 else "(??????????)"),
            f"MACD={macd:.2f} vs signal={macd_sig:.2f} " + ("(bullish)" if macd > macd_sig else "(bearish)"),
            f"???? {price:.2f} vs SMA20 {sma20:.2f} " + ("(uptrend)" if price > sma20 else "(downtrend)"),
            f"rule-score = {rule_score} (>=2 ? BUY, <=-2 ? SELL)",
            f"DQN ????????????? ?? ???????: BUY={dqn_actions[0]}, SELL={dqn_actions[1]}, HOLD={dqn_actions[2]}",
        ]

        return {
            "action": rule_action,
            "rule_score": rule_score,
            "dqn_action": dqn_action_name,
            "agreement": agreement,
            "confidence": round(min(1.0, abs(rule_score) / 4.0 + 0.3), 3),
            "ticker": self.ticker,
            "price": round(price, 2),
            "rsi": round(rsi, 1),
            "macd": round(macd, 2),
            "macd_signal": round(macd_sig, 2),
            "sma20": round(sma20, 2),
            "backtest": m,
            "reasons": reasons,
            "model_loaded": self.loaded,
        }

    def format_advice(self, r: dict) -> str:
        lines = [
            f"=== RL-????????: {r['ticker']} ===",
            f"???????????? (rule-based): {r['action']} (conf={r['confidence']}, score={r['rule_score']})",
            f"DQN-??????: {r['dqn_action']}  [{r['agreement']}]",
            "",
            f"????: {r['price']} | RSI={r['rsi']} | MACD={r['macd']}/{r['macd_signal']} | SMA20={r['sma20']}",
            "",
            "???????:",
        ]
        for x in r["reasons"]:
            lines.append(f"  ? {x}")
        bt = r["backtest"]
        lines.append("")
        lines.append(f"DQN backtest (in-sample): return={bt['total_return']:+.3f}, "
                     f"sharpe={bt['sharpe']:+.2f}, max_dd={bt['max_drawdown']:+.3f}, "
                     f"final_eq={bt['final_equity']:.2f}")
        if not r["model_loaded"]:
            lines.append("? DQN-?????? ?? ????????? ? ?????? rule-based")
        return "\n".join(lines)


if __name__ == "__main__":
    adv = FinancialAdvisorRL()
    res = adv.advise("????? ?? ???????? USD/RUB?")
    print(adv.format_advice(res))
