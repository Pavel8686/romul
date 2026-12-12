"""
romul_v0_3_numpy.py
Блок 3 — Нейросеть с нуля на NumPy.
Контейнер reasoning. Версия Romul v0.3.

Задача: собрать нейросеть вручную (без PyTorch/sklearn),
обучить на XOR. Это понимание "как это работает".
"""

import numpy as np
import matplotlib.pyplot as plt
import os
import json

os.makedirs("logs/day", exist_ok=True)

np.random.seed(42)  # воспроизводимость

# ============================================================
# ЧАСТЬ 1. Данные XOR
# ============================================================
print("=" * 60)
print("ЧАСТЬ 1. Данные XOR")
print("=" * 60)

X = np.array([
    [0, 0],
    [0, 1],
    [1, 0],
    [1, 1],
], dtype=np.float32)

y = np.array([[0], [1], [1], [0]], dtype=np.float32)

print(f"X.shape = {X.shape}")
print(f"y.shape = {y.shape}")
print(f"Примеры:\n{X}")
print(f"Метки:\n{y.ravel()}")
print()


# ============================================================
# ЧАСТЬ 2. Функции активации и потерь
# ============================================================
print("=" * 60)
print("ЧАСТЬ 2. Функции активации и потерь")
print("=" * 60)

def sigmoid(z):
    """Сигмоида: превращает любое число в (0, 1)."""
    return 1.0 / (1.0 + np.exp(-z))

def sigmoid_derivative(a):
    """Производная сигмоиды, где a = sigmoid(z)."""
    return a * (1.0 - a)

def mse_loss(y_pred, y_true):
    """Mean Squared Error — средний квадрат ошибки."""
    return np.mean((y_pred - y_true) ** 2)

def mse_loss_derivative(y_pred, y_true):
    """Производная MSE по y_pred."""
    return 2.0 * (y_pred - y_true) / y_true.shape[0]

print("sigmoid(0)   =", sigmoid(0))
print("sigmoid(2)   =", sigmoid(2))
print("sigmoid(-2)  =", sigmoid(-2))
print()


# ============================================================
# ЧАСТЬ 3. Инициализация весов
# ============================================================
print("=" * 60)
print("ЧАСТЬ 3. Инициализация весов")
print("=" * 60)

# Архитектура: 2 входа -> 4 нейрона скрытого слоя -> 1 выход
n_in, n_hidden, n_out = 2, 4, 1

# Маленькие случайные веса
W1 = np.random.randn(n_in, n_hidden) * 0.5
b1 = np.zeros((1, n_hidden))
W2 = np.random.randn(n_hidden, n_out) * 0.5
b2 = np.zeros((1, n_out))

print(f"W1: {W1.shape}  (вход -> скрытый)")
print(f"b1: {b1.shape}")
print(f"W2: {W2.shape}  (скрытый -> выход)")
print(f"b2: {b2.shape}")
print()


# ============================================================
# ЧАСТЬ 4. Forward pass
# ============================================================
print("=" * 60)
print("ЧАСТЬ 4. Forward pass")
print("=" * 60)

def forward(X, W1, b1, W2, b2):
    """Прогон данных через сеть."""
    Z1 = X @ W1 + b1          # линейная часть 1
    A1 = sigmoid(Z1)          # нелинейность 1
    Z2 = A1 @ W2 + b2         # линейная часть 2
    A2 = sigmoid(Z2)          # нелинейность 2 (выход)
    return Z1, A1, Z2, A2

Z1, A1, Z2, A2 = forward(X, W1, b1, W2, b2)
print("Предсказания до обучения:")
print(A2.ravel())
print(f"Loss до обучения: {mse_loss(A2, y):.4f}")
print()


# ============================================================
# ЧАСТЬ 5. Backprop + обучение
# ============================================================
print("=" * 60)
print("ЧАСТЬ 5. Обучение (backprop + градиентный спуск)")
print("=" * 60)

learning_rate = 1.0
epochs = 5000
losses = []

for epoch in range(epochs):
    # --- Forward ---
    Z1, A1, Z2, A2 = forward(X, W1, b1, W2, b2)

    # --- Loss ---
    loss = mse_loss(A2, y)
    losses.append(loss)

    # --- Backward ---
    # Градиент по выходу
    dA2 = mse_loss_derivative(A2, y)
    dZ2 = dA2 * sigmoid_derivative(A2)

    # Градиенты для W2, b2
    dW2 = A1.T @ dZ2
    db2 = np.sum(dZ2, axis=0, keepdims=True)

    # Градиент для скрытого слоя
    dA1 = dZ2 @ W2.T
    dZ1 = dA1 * sigmoid_derivative(A1)

    # Градиенты для W1, b1
    dW1 = X.T @ dZ1
    db1 = np.sum(dZ1, axis=0, keepdims=True)

    # --- Обновление весов ---
    W2 -= learning_rate * dW2
    b2 -= learning_rate * db2
    W1 -= learning_rate * dW1
    b1 -= learning_rate * db1

    # Логирование
    if epoch % 500 == 0:
        print(f"Epoch {epoch:5d} | Loss = {loss:.6f}")

print(f"Epoch {epochs-1:5d} | Loss = {losses[-1]:.6f}")
print()


# ============================================================
# ЧАСТЬ 6. Проверка после обучения
# ============================================================
print("=" * 60)
print("ЧАСТЬ 6. Результат после обучения")
print("=" * 60)

_, _, _, A2_final = forward(X, W1, b1, W2, b2)

print("Предсказания (вероятности) и метки:")
for i in range(len(X)):
    pred = A2_final[i, 0]
    true = y[i, 0]
    rounded = round(pred)
    mark = "✓" if rounded == true else "✗"
    print(f"  x={X[i]} -> предсказано {pred:.4f} (округл. {rounded}), истина {true} {mark}")

accuracy = np.mean(np.round(A2_final) == y)
print(f"\nAccuracy: {accuracy * 100:.1f}%")
print()


# ============================================================
# ЧАСТЬ 7. График обучения
# ============================================================
print("=" * 60)
print("ЧАСТЬ 7. График обучения")
print("=" * 60)

fig, axes = plt.subplots(1, 2, figsize=(12, 5))

# Левый: кривая loss
axes[0].plot(losses, linewidth=2)
axes[0].set_xlabel("Epoch")
axes[0].set_ylabel("Loss (MSE)")
axes[0].set_title("Кривая обучения Romul v0.3")
axes[0].grid(alpha=0.3)
axes[0].set_yscale("log")

# Правый: как сеть разделила пространство
# Сетка точек 50x50
xx, yy = np.meshgrid(np.linspace(-0.5, 1.5, 50), np.linspace(-0.5, 1.5, 50))
grid = np.c_[xx.ravel(), yy.ravel()].astype(np.float32)
_, _, _, grid_pred = forward(grid, W1, b1, W2, b2)
grid_pred = grid_pred.reshape(xx.shape)

axes[1].contourf(xx, yy, grid_pred, levels=20, cmap="RdBu_r", alpha=0.7)
# Точки XOR
for i in range(len(X)):
    color = "white" if y[i, 0] == 1 else "black"
    axes[1].scatter(X[i, 0], X[i, 1], s=200, c=color,
                    edgecolors="yellow", linewidths=2, zorder=5)
axes[1].set_xlabel("x1")
axes[1].set_ylabel("x2")
axes[1].set_title("Разделение пространства (XOR)")
axes[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig("logs/day/romul_v0_3_xor.png", dpi=100)
plt.close()
print("График: logs/day/romul_v0_3_xor.png")
print()


# ============================================================
# ЧАСТЬ 8. Сохранение результата
# ============================================================
print("=" * 60)
print("ЧАСТЬ 8. Сохранение результата")
print("=" * 60)

report = {
    "version": "v0.3",
    "task": "XOR",
    "architecture": "2 -> 4 (sigmoid) -> 1 (sigmoid)",
    "learning_rate": learning_rate,
    "epochs": epochs,
    "final_loss": float(losses[-1]),
    "accuracy": float(accuracy),
    "predictions": A2_final.ravel().tolist(),
}
with open("logs/day/romul_v0_3_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("Отчёт: logs/day/romul_v0_3_report.json")

print()
print("=" * 60)
print("Romul v0.3 — понимает причину.")
print("=" * 60)