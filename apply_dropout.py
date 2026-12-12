from pathlib import Path
P = Path("scripts/rl_agent.py")
src = P.read_text(encoding="utf-8")

OLD = """        self.net = nn.Sequential(
            nn.Linear(state_size, hidden),
            nn.ReLU(),
            nn.Linear(hidden, hidden),
            nn.ReLU(),
            nn.Linear(hidden, action_size),
        )
"""
NEW = """        self.net = nn.Sequential(
            nn.Linear(state_size, hidden),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden, hidden),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden, action_size),
        )
"""
if OLD in src:
    src = src.replace(OLD, NEW, 1)
    print("dropout added")
else:
    print("QNetwork block not found")
P.write_text(src, encoding="utf-8")
print("DONE")
