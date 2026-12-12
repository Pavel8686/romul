# G:\Romul\scripts\_write_test_ewc.py
from pathlib import Path

CONTENT = r'''# G:\Romul\scripts\test_ewc.py
"""Тест EWC: сравнение забывания с EWC и без.

Задачи: XOR (2 класса) → AND (2 класса).
Модель: MLP 2→8→8→2.
Метрики: accuracy на XOR после обучения AND.
"""
import sys, os, copy
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from scripts.ewc import EWC


class MLP(nn.Module):
    def __init__(self):
        super().__init__()
        self.fc1 = nn.Linear(2, 8)
        self.fc2 = nn.Linear(8, 8)
        self.fc3 = nn.Linear(8, 2)

    def forward(self, x, labels=None):
        h = torch.relu(self.fc1(x))
        h = torch.relu(self.fc2(h))
        logits = self.fc3(h)
        if labels is not None:
            loss = nn.functional.cross_entropy(logits, labels)
            return type("Out", (), {"loss": loss, "logits": logits})()
        return logits


def make_data(task, n=200):
    X = torch.randn(n, 2)
    if task == "xor":
        # (+,+ -> 0), (-,- -> 0), (+,- -> 1), (-,+ -> 1)
        y = ((X[:, 0] > 0) ^ (X[:, 1] > 0)).long()
    elif task == "and":
        y = ((X[:, 0] > 0) & (X[:, 1] > 0)).long()
    else:
        raise ValueError(task)
    return TensorDataset(X, y)


def train_epoch(model, loader, optimizer, ewc=None, lam=1000.0):
    model.train()
    total_loss = 0.0
    for x, y in loader:
        optimizer.zero_grad()
        out = model(x, y)
        loss = out.loss
        if ewc is not None:
            loss = loss + ewc.loss(model, lam=lam)
        loss.backward()
        optimizer.step()
        total_loss += loss.item()
    return total_loss / len(loader)


def accuracy(model, loader):
    model.eval()
    correct = total = 0
    with torch.no_grad():
        for x, y in loader:
            logits = model(x)
            pred = logits.argmax(dim=-1)
            correct += (pred == y).sum().item()
            total += y.numel()
    return correct / max(total, 1)


def run(use_ewc: bool, lam: float = 1000.0, seed: int = 42):
    torch.manual_seed(seed)
    model = MLP()

    # 1. Train XOR
    xor_ds = make_data("xor")
    xor_loader = DataLoader(xor_ds, batch_size=32, shuffle=True)
    opt = optim.Adam(model.parameters(), lr=0.01)
    for _ in range(50):
        train_epoch(model, xor_loader, opt)
    acc_xor_before = accuracy(model, xor_loader)

    # 2. EWC на XOR
    ewc = None
    if use_ewc:
        ewc = EWC(model, dataloader=xor_loader, fisher_samples=50)

    # 3. Train AND
    and_ds = make_data("and")
    and_loader = DataLoader(and_ds, batch_size=32, shuffle=True)
    opt = optim.Adam(model.parameters(), lr=0.01)
    for _ in range(50):
        train_epoch(model, and_loader, opt, ewc=ewc, lam=lam)
    acc_and_after = accuracy(model, and_loader)
    acc_xor_after = accuracy(model, xor_loader)

    return {
        "xor_before": round(acc_xor_before, 3),
        "and_after": round(acc_and_after, 3),
        "xor_after": round(acc_xor_after, 3),
        "forgetting": round(acc_xor_before - acc_xor_after, 3),
    }


if __name__ == "__main__":
    print("=== Без EWC ===")
    r1 = run(use_ewc=False)
    print(r1)

    print("\n=== С EWC (λ=1000) ===")
    r2 = run(use_ewc=True, lam=1000.0)
    print(r2)

    print("\n=== С EWC (λ=5000) ===")
    r3 = run(use_ewc=True, lam=5000.0)
    print(r3)

    print("\n=== Итог ===")
    print(f"  Без EWC:    forgetting = {r1['forgetting']:+.3f} (XOR {r1['xor_before']} → {r1['xor_after']})")
    print(f"  EWC λ=1000: forgetting = {r2['forgetting']:+.3f} (XOR {r2['xor_before']} → {r2['xor_after']})")
    print(f"  EWC λ=5000: forgetting = {r3['forgetting']:+.3f} (XOR {r3['xor_before']} → {r3['xor_after']})")
    if r2["forgetting"] < r1["forgetting"]:
        print("  ✅ EWC λ=1000 уменьшает забывание")
    if r3["forgetting"] < r1["forgetting"]:
        print("  ✅ EWC λ=5000 уменьшает забывание")
'''

out = Path(r"G:\Romul\scripts\test_ewc.py")
out.write_text(CONTENT, encoding="utf-8")
print(f"written: {out} ({out.stat().st_size} bytes)")