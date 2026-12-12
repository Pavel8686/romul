from pathlib import Path

P = Path("scripts/trading_env.py")
src = P.read_text(encoding="utf-8")

# ???? 1: BUY ? ?????? ????????
OLD1 = """        if action == 0:  # BUY
            if self.shares == 0 and self.cash > 0:
                # ?????? ?? ???? ???
                lots = self.cash / price
                cost = lots * price * (1 + self.commission)
                if cost <= self.cash:
                    self.shares = lots
                    self.cash -= cost
                    self.position = 1
"""
NEW1 = """        if action == 0:  # BUY
            if self.shares == 0 and self.cash > 0:
                # v3.32.1-fix: ???????? ?? cash / (1 + commission), ????? ???????? ??????? ???
                invest = self.cash / (1 + self.commission)
                lots = invest / price
                cost = lots * price * (1 + self.commission)
                if cost <= self.cash + 1e-9:
                    self.shares = lots
                    self.cash -= cost
                    self.position = 1
"""
if OLD1 not in src:
    print("NOT FOUND BUY block")
    raise SystemExit(1)
src = src.replace(OLD1, NEW1, 1)

# ???? 2: ?????? ?? step ????? done
OLD2 = """    def step(self, action: int):
        t = self.t
        price = float(self.price[t])
"""
NEW2 = """    def step(self, action: int):
        # v3.32.1-fix: ?????? ?? ?????? step ????? terminated
        if self.t >= self.n_steps - 1:
            return np.zeros(7, dtype=np.float32), 0.0, True, False, {
                "equity": self._equity(self.n_steps - 1),
                "step": self.t,
            }
        t = self.t
        price = float(self.price[t])
"""
if OLD2 not in src:
    print("NOT FOUND step head")
    raise SystemExit(1)
src = src.replace(OLD2, NEW2, 1)

P.write_text(src, encoding="utf-8")
print("PATCH APPLIED")
