"""
V3.32.2: DQN-????? ?? PyTorch ??? TradingEnv.
"""
from __future__ import annotations

import random
from collections import deque
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim


class QNetwork(nn.Module):
    def __init__(self, state_size: int = 7, action_size: int = 3, hidden: int = 128):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(state_size, hidden),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden, hidden),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden, action_size),
        )

    def forward(self, x):
        return self.net(x)


class ReplayBuffer:
    def __init__(self, capacity: int = 10000):
        self.buf = deque(maxlen=capacity)

    def push(self, state, action, reward, next_state, done):
        self.buf.append((state, action, reward, next_state, done))

    def sample(self, batch_size: int):
        batch = random.sample(self.buf, batch_size)
        s, a, r, s2, d = zip(*batch)
        return (
            np.array(s, dtype=np.float32),
            np.array(a, dtype=np.int64),
            np.array(r, dtype=np.float32),
            np.array(s2, dtype=np.float32),
            np.array(d, dtype=np.float32),
        )

    def __len__(self):
        return len(self.buf)


class DQNAgent:
    def __init__(self, state_size=7, action_size=3, hidden=128,
                 lr=1e-3, gamma=0.99, device=None):
        self.state_size = state_size
        self.action_size = action_size
        self.gamma = gamma
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")

        self.q = QNetwork(state_size, action_size, hidden).to(self.device)
        self.q_target = QNetwork(state_size, action_size, hidden).to(self.device)
        self.q_target.load_state_dict(self.q.state_dict())
        self.q_target.eval()

        self.optimizer = optim.Adam(self.q.parameters(), lr=lr)
        self.loss_fn = nn.MSELoss()
        self.memory = ReplayBuffer(capacity=20000)
        self.steps = 0
        self.epsilon = 1.0

    # ---- ????? ???????? ------------------------------------------------

    def act(self, state, epsilon=None):
        eps = self.epsilon if epsilon is None else epsilon
        if random.random() < eps:
            return random.randrange(self.action_size)
        with torch.no_grad():
            s = torch.tensor(state, dtype=torch.float32, device=self.device).unsqueeze(0)
            q = self.q(s)
            return int(q.argmax(dim=1).item())

    # ---- ???? ??? ???????? --------------------------------------------

    def train_step(self, batch_size: int = 64):
        if len(self.memory) < batch_size:
            return None
        s, a, r, s2, d = self.memory.sample(batch_size)
        s = torch.tensor(s, device=self.device)
        a = torch.tensor(a, device=self.device)
        r = torch.tensor(r, device=self.device)
        s2 = torch.tensor(s2, device=self.device)
        d = torch.tensor(d, device=self.device)

        q_vals = self.q(s).gather(1, a.unsqueeze(1)).squeeze(1)
        with torch.no_grad():
            q_next = self.q_target(s2).max(dim=1)[0]
            target = r + self.gamma * q_next * (1.0 - d)
        loss = self.loss_fn(q_vals, target)

        self.optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.q.parameters(), 1.0)
        self.optimizer.step()
        self.steps += 1
        return float(loss.item())

    def sync_target(self):
        self.q_target.load_state_dict(self.q.state_dict())

    # ---- ?????? ???? ???????? ------------------------------------------

    def train(self, env, episodes: int = 200, batch_size: int = 64,
              eps_start: float = 1.0, eps_end: float = 0.05,
              eps_decay: float = 0.995, target_sync: int = 10,
              verbose: bool = True):
        history = []
        best_equity = -1e9
        for ep in range(1, episodes + 1):
            state, _ = env.reset()
            done = False
            ep_loss = 0.0
            n_loss = 0
            while not done:
                action = self.act(state)
                next_state, reward, terminated, truncated, info = env.step(action)
                done = terminated or truncated
                self.memory.push(state, action, reward, next_state, float(done))
                loss = self.train_step(batch_size)
                if loss is not None:
                    ep_loss += loss
                    n_loss += 1
                state = next_state
            self.epsilon = max(eps_end, self.epsilon * eps_decay)
            if ep % target_sync == 0:
                self.sync_target()
            m = env.metrics()
            history.append({"episode": ep, "loss": ep_loss / max(n_loss, 1),
                            "epsilon": round(self.epsilon, 3), **m})
            if m["final_equity"] > best_equity:
                best_equity = m["final_equity"]
            if verbose and (ep % 10 == 0 or ep == 1):
                print(f"ep {ep:4d} | loss {ep_loss/max(n_loss,1):.4f} | "
                      f"eps {self.epsilon:.3f} | eq {m['final_equity']:.2f} | "
                      f"ret {m['total_return']:+.3f} | sharpe {m['sharpe']:+.2f}")
        return history

    # ---- ?????????? ----------------------------------------------------

    def save(self, path):
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        torch.save({
            "q": self.q.state_dict(),
            "q_target": self.q_target.state_dict(),
            "optimizer": self.optimizer.state_dict(),
            "steps": self.steps,
            "epsilon": self.epsilon,
            "state_size": self.state_size,
            "action_size": self.action_size,
        }, p)
        return p

    def load(self, path):
        p = Path(path)
        ck = torch.load(p, map_location=self.device)
        self.q.load_state_dict(ck["q"])
        self.q_target.load_state_dict(ck["q_target"])
        self.optimizer.load_state_dict(ck["optimizer"])
        self.steps = ck.get("steps", 0)
        self.epsilon = ck.get("epsilon", 0.05)
        return self


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "scripts")
    from trading_env import load_prices, TradingEnv

    df = load_prices("USD/RUB", "moex", 1000)
    env = TradingEnv(df)
    agent = DQNAgent()
    print(f"device: {agent.device}")
    print("--- 10 ???????? (????????) ---")
    hist = agent.train(env, episodes=10, verbose=True)
    print("\nlast 3 episodes:")
    for h in hist[-3:]:
        print(f"  ep {h['episode']}: loss {h['loss']:.4f} eps {h['epsilon']} "
              f"eq {h['final_equity']:.2f} ret {h['total_return']:+.3f} sharpe {h['sharpe']:+.2f}")
    p = agent.save("models/v3.32/dqn_test.pt")
    print(f"saved: {p} ({p.stat().st_size} bytes)")
    agent2 = DQNAgent().load(p)
    print(f"loaded: steps={agent2.steps}, epsilon={agent2.epsilon}")
