"""
romul_v0_6_lstm.py
Блок 6 — LSTM. Контейнер reasoning. Дополнение к v0.6.

Задача: научить Romul предсказывать следующее число
в арифметической последовательности.

Это знакомство с рекуррентными сетями и "памятью" о прошлых шагах.
"""

import torch
import torch.nn as nn
import numpy as np
import matplotlib.pyplot as plt
import os
import json
import time

torch.manual_seed(42)
np.random.seed(42)
os.makedirs("logs/day", exist_ok=True)
os.makedirs("models/v0.6", exist_ok=True)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Устройство: {device}")
print()


# ============================================================
# ЧАСТЬ 1. Генерация данных
# ============================================================
print("=" * 60)
print("ЧАСТЬ 1. Генерация последовательностей")
print("=" * 60)

SEQ_LEN = 5      # длина входа
N_SAMPLES = 2000 # сколько примеров

def make_sequence():
    """Случайная арифметическая последовательность."""
    start = np.random.uniform(0, 10)
    step  = np.random.uniform(1, 5)
    return np.array([start + step * i for i in range(SEQ_LEN + 1)], dtype=np.float32)

# Генерируем
data = np.stack([make_sequence() for _ in range(N_SAMPLES)])

# Вход: первые SEQ_LEN чисел. Цель: последнее.
X = data[:, :SEQ_LEN]   # (N, SEQ_LEN)
y = data[:, SEQ_LEN]    # (N,)

# Нормализация (простая: делим на 100 — числа примерно 0..30)
X = X / 50.0
y = y / 50.0

# Train/val split
n_train = int(0.8 * N_SAMPLES)
X_train, y_train = X[:n_train], y[:n_train]
X_val,   y_val   = X[n_train:], y[n_train:]

print(f"Всего примеров: {N_SAMPLES}")
print(f"SEQ_LEN = {SEQ_LEN}")
print(f"Train: {len(X_train)}, Val: {len(X_val)}")
print(f"Пример: {data[0].tolist()}")
print()


# ============================================================
# ЧАСТЬ 2. Модель LSTM
# ============================================================
print("=" * 60)
print("ЧАСТЬ 2. Модель LSTM")
print("=" * 60)

class RomulLSTM(nn.Module):
    def __init__(self, hidden_size=32):
        super().__init__()
        # input_size=1: каждое число — отдельный шаг
        # batch_first=True: вход имеет форму (B, T, 1)
        self.lstm = nn.LSTM(input_size=1, hidden_size=hidden_size,
                            num_layers=1, batch_first=True)
        self.fc = nn.Linear(hidden_size, 1)

    def forward(self, x):
        # x: (B, T) -> (B, T, 1)
        x = x.unsqueeze(-1)
        # out: (B, T, hidden), (h, c) — последнее состояние
        out, (h, c) = self.lstm(x)
        # Берём выход последнего шага
        last = out[:, -1, :]   # (B, hidden)
        return self.fc(last).squeeze(-1)   # (B,)

model = RomulLSTM().to(device)
print(model)

total_params = sum(p.numel() for p in model.parameters())
print(f"\nВсего параметров: {total_params:,}")
print()


# ============================================================
# ЧАСТЬ 3. Loss, оптимизатор, тензоры
# ============================================================
X_train_t = torch.tensor(X_train, dtype=torch.float32).to(device)
y_train_t = torch.tensor(y_train, dtype=torch.float32).to(device)
X_val_t   = torch.tensor(X_val,   dtype=torch.float32).to(device)
y_val_t   = torch.tensor(y_val,   dtype=torch.float32).to(device)

criterion = nn.MSELoss()
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)

print(f"Loss:      MSELoss")
print(f"Optimizer: Adam (lr=1e-3)")
print()


# ============================================================
# ЧАСТЬ 4. Обучение
# ============================================================
print("=" * 60)
print("ЧАСТЬ 4. Обучение")
print("=" * 60)

EPOCHS = 50
BATCH_SIZE = 64

n_train = len(X_train_t)
best_val_loss = float("inf")
history = {"train_loss": [], "val_loss": []}

start_time = time.time()

for epoch in range(1, EPOCHS + 1):
    # --- Train по батчам ---
    model.train()
    perm = torch.randperm(n_train)
    train_loss_sum = 0.0
    for i in range(0, n_train, BATCH_SIZE):
        idx = perm[i:i+BATCH_SIZE]
        xb, yb = X_train_t[idx], y_train_t[idx]
        optimizer.zero_grad()
        pred = model(xb)
        loss = criterion(pred, yb)
        loss.backward()
        optimizer.step()
        train_loss_sum += loss.item() * len(idx)
    train_loss = train_loss_sum / n_train

    # --- Val ---
    model.eval()
    with torch.no_grad():
        pred_val = model(X_val_t)
        val_loss = criterion(pred_val, y_val_t).item()

    history["train_loss"].append(train_loss)
    history["val_loss"].append(val_loss)

    if val_loss < best_val_loss:
        best_val_loss = val_loss
        torch.save(model.state_dict(), "models/v0.6/lstm_best.pt")

    if epoch % 5 == 0 or epoch == 1:
        print(f"Epoch {epoch:3d}/{EPOCHS} | train_loss={train_loss:.6f} | val_loss={val_loss:.6f}")

elapsed = time.time() - start_time
print(f"\nВремя обучения: {elapsed:.1f} сек")
print(f"Лучший val_loss: {best_val_loss:.6f}")
print()


# ============================================================
# ЧАСТЬ 5. Проверка на конкретных примерах
# ============================================================
print("=" * 60)
print("ЧАСТЬ 5. Проверка на примерах")
print("=" * 60)

model.load_state_dict(torch.load("models/v0.6/lstm_best.pt"))
model.eval()

test_seqs = [
    [1, 2, 3, 4, 5],         # ожидаем 6
    [10, 20, 30, 40, 50],    # ожидаем 60
    [3, 6, 9, 12, 15],       # ожидаем 18
    [0, 5, 10, 15, 20],      # ожидаем 25
]

with torch.no_grad():
    for seq in test_seqs:
        seq_norm = torch.tensor([[v/50.0 for v in seq]], dtype=torch.float32).to(device)
        pred = model(seq_norm).item() * 50.0
        expected = seq[-1] + (seq[-1] - seq[-2])
        error = abs(pred - expected)
        print(f"  {seq} -> предсказано {pred:.2f}, ожидалось {expected}, ошибка {error:.3f}")

print()


# ============================================================
# ЧАСТЬ 6. График
# ============================================================
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

axes[0].plot(history["train_loss"], label="train", linewidth=2)
axes[0].plot(history["val_loss"],   label="val",   linewidth=2)
axes[0].set_xlabel("Epoch")
axes[0].set_ylabel("MSE")
axes[0].set_title("LSTM: Loss")
axes[0].legend()
axes[0].grid(alpha=0.3)
axes[0].set_yscale("log")

# Scatter: предсказания vs истина на валидации
model.eval()
with torch.no_grad():
    pred_val = model(X_val_t).cpu().numpy() * 50.0
    true_val = y_val * 50.0

axes[1].scatter(true_val, pred_val, alpha=0.3, s=10)
lim = max(true_val.max(), pred_val.max()) * 1.05
axes[1].plot([0, lim], [0, lim], "r--", label="идеал")
axes[1].set_xlabel("Истина")
axes[1].set_ylabel("Предсказание")
axes[1].set_title("LSTM: предсказание vs истина")
axes[1].legend()
axes[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig("logs/day/romul_v0_6_lstm_curves.png", dpi=100)
plt.close()
print(f"График: logs/day/romul_v0_6_lstm_curves.png")
print()


# ============================================================
# ЧАСТЬ 7. Отчёт
# ============================================================
report = {
    "version": "v0.6",
    "architecture": "LSTM",
    "task": "arithmetic_sequence_prediction",
    "seq_len": SEQ_LEN,
    "hidden_size": 32,
    "batch_size": BATCH_SIZE,
    "optimizer": "Adam",
    "lr": 1e-3,
    "epochs": EPOCHS,
    "best_val_loss": float(best_val_loss),
    "training_time_sec": round(elapsed, 2),
    "total_params": total_params,
}
with open("logs/day/romul_v0_6_lstm_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("Отчёт: logs/day/romul_v0_6_lstm_report.json")

print()
print("=" * 60)
print("Romul v0.6 — LSTM обучен.")
print("=" * 60)