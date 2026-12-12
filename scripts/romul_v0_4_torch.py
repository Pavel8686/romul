"""
romul_v0_4_torch.py
Блок 4 — PyTorch. Контейнер reasoning. Версия Romul v0.4.

Задача: решить ту же XOR-задачу, что в Блоке 3, но на PyTorch.
Сравнить: код, скорость, точность.
"""

import torch
import torch.nn as nn
import numpy as np
import matplotlib.pyplot as plt
import os
import json
import time

os.makedirs("logs/day", exist_ok=True)
torch.manual_seed(42)
np.random.seed(42)

# ============================================================
# ЧАСТЬ 1. Данные XOR как тензоры
# ============================================================
print("=" * 60)
print("ЧАСТЬ 1. Данные XOR (тензоры)")
print("=" * 60)

X = torch.tensor([
    [0.0, 0.0],
    [0.0, 1.0],
    [1.0, 0.0],
    [1.0, 1.0],
], dtype=torch.float32)

y = torch.tensor([[0.0], [1.0], [1.0], [0.0]], dtype=torch.float32)

print(f"X.shape = {X.shape}")
print(f"y.shape = {y.shape}")
print(f"X.device = {X.device}")
print(f"X.requires_grad = {X.requires_grad}")
print()


# ============================================================
# ЧАСТЬ 2. Модель через nn.Module
# ============================================================
print("=" * 60)
print("ЧАСТЬ 2. Модель: 2 -> 4 -> 1")
print("=" * 60)

class RomulXOR(nn.Module):
    def __init__(self):
        super().__init__()
        # Те же слои, что и вручную в Блоке 3
        self.hidden = nn.Linear(2, 4)   # W1, b1
        self.output = nn.Linear(4, 1)   # W2, b2
        self.activation = nn.Sigmoid()

    def forward(self, x):
        x = self.activation(self.hidden(x))  # Z1 -> A1
        x = self.activation(self.output(x))  # Z2 -> A2
        return x

model = RomulXOR()
print(model)
print()

# Сколько параметров?
total_params = sum(p.numel() for p in model.parameters())
print(f"Всего параметров: {total_params}")
for name, param in model.named_parameters():
    print(f"  {name}: {param.shape}")
print()


# ============================================================
# ЧАСТЬ 3. Loss и оптимизатор
# ============================================================
print("=" * 60)
print("ЧАСТЬ 3. Loss (MSE) и оптимизатор (SGD)")
print("=" * 60)

criterion = nn.MSELoss()
optimizer = torch.optim.SGD(model.parameters(), lr=1.0)

print(f"Loss:       {criterion}")
print(f"Optimizer:  {optimizer}")
print()


# ============================================================
# ЧАСТЬ 4. Проверка до обучения
# ============================================================
print("=" * 60)
print("ЧАСТЬ 4. Предсказания до обучения")
print("=" * 60)

with torch.no_grad():
    y_pred_init = model(X)
    loss_init = criterion(y_pred_init, y).item()

print(f"Предсказания: {y_pred_init.ravel().tolist()}")
print(f"Loss до обучения: {loss_init:.4f}")
print()


# ============================================================
# ЧАСТЬ 5. Обучение
# ============================================================
print("=" * 60)
print("ЧАСТЬ 5. Обучение")
print("=" * 60)

epochs = 5000
losses = []
start_time = time.time()

for epoch in range(epochs):
    # --- Forward ---
    y_pred = model(X)
    loss = criterion(y_pred, y)

    # --- Backward ---
    optimizer.zero_grad()   # обнулить старые градиенты
    loss.backward()         # autograd посчитал всё сам

    # --- Шаг оптимизатора ---
    optimizer.step()        # w -= lr * w.grad

    losses.append(loss.item())

    if epoch % 500 == 0:
        print(f"Epoch {epoch:5d} | Loss = {loss.item():.6f}")

elapsed = time.time() - start_time
print(f"Epoch {epochs-1:5d} | Loss = {losses[-1]:.6f}")
print(f"Время обучения: {elapsed:.3f} сек")
print()


# ============================================================
# ЧАСТЬ 6. Проверка после обучения
# ============================================================
print("=" * 60)
print("ЧАСТЬ 6. Результат после обучения")
print("=" * 60)

model.eval()
with torch.no_grad():
    y_pred_final = model(X)

for i in range(len(X)):
    pred = y_pred_final[i, 0].item()
    true = y[i, 0].item()
    rounded = round(pred)
    mark = "✓" if rounded == true else "✗"
    print(f"  x={X[i].tolist()} -> {pred:.4f} (округл. {rounded}), истина {true} {mark}")

accuracy = (torch.round(y_pred_final) == y).float().mean().item()
print(f"\nAccuracy: {accuracy * 100:.1f}%")
print()


# ============================================================
# ЧАСТЬ 7. График
# ============================================================
print("=" * 60)
print("ЧАСТЬ 7. График обучения")
print("=" * 60)

fig, axes = plt.subplots(1, 2, figsize=(12, 5))

# Левый: кривая loss
axes[0].plot(losses, linewidth=2, color="orange")
axes[0].set_xlabel("Epoch")
axes[0].set_ylabel("Loss (MSE)")
axes[0].set_title("PyTorch обучение Romul v0.4")
axes[0].grid(alpha=0.3)
axes[0].set_yscale("log")

# Правый: разделение пространства
xx, yy = np.meshgrid(np.linspace(-0.5, 1.5, 50), np.linspace(-0.5, 1.5, 50))
grid = torch.tensor(np.c_[xx.ravel(), yy.ravel()], dtype=torch.float32)
with torch.no_grad():
    grid_pred = model(grid).numpy().reshape(xx.shape)

axes[1].contourf(xx, yy, grid_pred, levels=20, cmap="RdBu_r", alpha=0.7)
for i in range(len(X)):
    color = "white" if y[i, 0].item() == 1 else "black"
    axes[1].scatter(X[i, 0].item(), X[i, 1].item(), s=200, c=color,
                    edgecolors="yellow", linewidths=2, zorder=5)
axes[1].set_xlabel("x1")
axes[1].set_ylabel("x2")
axes[1].set_title("Разделение пространства (PyTorch)")
axes[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig("logs/day/romul_v0_4_xor_torch.png", dpi=100)
plt.close()
print("График: logs/day/romul_v0_4_xor_torch.png")
print()


# ============================================================
# ЧАСТЬ 8. Сохранение модели и отчёта
# ============================================================
print("=" * 60)
print("ЧАСТЬ 8. Сохранение")
print("=" * 60)

# Сохраняем веса модели (state_dict)
os.makedirs("models/v0.4", exist_ok=True)
torch.save(model.state_dict(), "models/v0.4/romul_xor.pt")
print("Модель: models/v0.4/romul_xor.pt")

# Отчёт
report = {
    "version": "v0.4",
    "task": "XOR",
    "framework": "PyTorch",
    "architecture": "2 -> 4 (sigmoid) -> 1 (sigmoid)",
    "learning_rate": 1.0,
    "epochs": epochs,
    "final_loss": float(losses[-1]),
    "accuracy": float(accuracy),
    "training_time_sec": round(elapsed, 4),
    "total_params": total_params,
    "comparison_with_v0_3": {
        "v0_3_final_loss": 0.000697,
        "v0_4_final_loss": float(losses[-1]),
        "v0_3_lines_of_code": "~150 (backprop вручную)",
        "v0_4_lines_of_code": "~80 (autograd)",
    }
}
with open("logs/day/romul_v0_4_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("Отчёт:  logs/day/romul_v0_4_report.json")

print()
print("=" * 60)
print("Romul v0.4 — работает быстро.")
print("=" * 60)