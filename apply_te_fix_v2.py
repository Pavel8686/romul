from pathlib import Path

P = Path("scripts/trading_env.py")
src = P.read_text(encoding="utf-8")

# Fix 1: BUY with commission
OLD1 = "                lots = self.cash / price\n"
NEW1 = (
    "                invest = self.cash / (1 + self.commission)  # v3.32.1-fix\n"
    "                lots = invest / price\n"
)
if OLD1 in src:
    src = src.replace(OLD1, NEW1, 1)
    print("BUY fixed")
else:
    print("BUY line not found")

# Fix 2: step guard
OLD2 = "    def step(self, action: int):\n        t = self.t\n"
NEW2 = (
    "    def step(self, action: int):\n"
    "        if self.t >= self.n_steps - 1:\n"
    "            return np.zeros(7, dtype=np.float32), 0.0, True, False, {\n"
    "                'equity': self._equity(self.n_steps - 1),\n"
    "                'step': self.t,\n"
    "            }\n"
    "        t = self.t\n"
)
if OLD2 in src:
    src = src.replace(OLD2, NEW2, 1)
    print("step guard added")
else:
    print("step head not found")

P.write_text(src, encoding="utf-8")
print("PATCH DONE")
