"""
train.py
Блок 5 — Универсальный тренер Romul v0.5.
Контейнер reasoning.

Обучает MLP на MNIST с:
- train loop по батчам
- валидацией на каждой эпохе
- регуляризацией (Dropout + weight_decay)
- early stopping
- сохранением лучшего чекпоинта
"""

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
import matplotlib.pyplot as plt
import os
import json
import time

# Воспроизводимость
torch.manual_seed(42)

# Папки
os.makedirs("data/mnist", exist_ok=True)
os.makedirs("logs/day", exist_ok=True)
os.makedirs("models/v0.5", exist_ok=True)

# Устройство (CPU/GPU)
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Устройство: {device}")
print()

# ============================================================
# ЧАСТЬ 1. Данные MNIST
# ============================================================
print("=" * 60)
print("ЧАСТЬ 1. Загрузка MNIST")
print("=" * 60)

# transforms: превращаем PIL-картинку в тензор и нормализуем
transform = transforms.Compose([
    transforms.ToTensor(),
    transforms.Normalize((0.1307,), (0.3081,)),  # стандартные mean/std MNIST
])

train_ds = datasets.MNIST("data/mnist", train=True,  download=True, transform=transform)
val_ds   = datasets.MNIST("data/mnist", train=False, download=True, transform=transform)

print(f"Train: {len(train_ds)} примеров")
print(f"Val:   {len(val_ds)} примеров")
print()

# DataLoader — разбивает на батчи и перемешивает
BATCH_SIZE = 64

train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True,  num_workers=0)
val_loader   = DataLoader(val_ds,   batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

print(f"BATCH_SIZE = {BATCH_SIZE}")
print(f"Батчей в train: {len(train_loader)}")
print(f"Батчей в val:   {len(val_loader)}")
print()


# ============================================================
# ЧАСТЬ 2. Модель MLP
# ============================================================
print("=" * 60)
print("ЧАСТЬ 2. Модель MLP")
print("=" * 60)

class RomulMLP(nn.Module):
    def __init__(self, hidden1=128, hidden2=64, dropout=0.2):
        super().__init__()
        self.net = nn.Sequential(
            nn.Flatten(),                       # (B, 1, 28, 28) -> (B, 784)
            nn.Linear(28 * 28, hidden1),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden1, hidden2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden2, 10),             # 10 классов
        )

    def forward(self, x):
        return self.net(x)

model = RomulMLP().to(device)
print(model)

total_params = sum(p.numel() for p in model.parameters())
print(f"\nВсего параметров: {total_params:,}")
print()


# ============================================================
# ЧАСТЬ 3. Loss и оптимизатор
# ============================================================
print("=" * 60)
print("ЧАСТЬ 3. Loss и оптимизатор")
print("=" * 60)

criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-5)
# weight_decay — это L2-регуляризация

print(f"Loss:      {criterion}")
print(f"Optimizer: Adam (lr=1e-3, weight_decay=1e-5)")
print()


# ============================================================
# ЧАСТЬ 4. Функции train/val шага
# ============================================================
def train_epoch(model, loader, criterion, optimizer, device):
    model.train()
    total_loss, correct, total = 0.0, 0, 0
    for x, y in loader:
        x, y = x.to(device), y.to(device)
        optimizer.zero_grad()
        logits = model(x)
        loss = criterion(logits, y)
        loss.backward()
        optimizer.step()

        total_loss += loss.item() * x.size(0)
        correct += (logits.argmax(1) == y).sum().item()
        total += x.size(0)
    return total_loss / total, correct / total


def val_epoch(model, loader, criterion, device):
    model.eval()
    total_loss, correct, total = 0.0, 0, 0
    with torch.no_grad():
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            logits = model(x)
            loss = criterion(logits, y)

            total_loss += loss.item() * x.size(0)
            correct += (logits.argmax(1) == y).sum().item()
            total += x.size(0)
    return total_loss / total, correct / total


# ============================================================
# ЧАСТЬ 5. Обучение с early stopping и чекпоинтами
# ============================================================
print("=" * 60)
print("ЧАСТЬ 5. Обучение")
print("=" * 60)

EPOCHS = 10
PATIENCE = 3  # early stopping: сколько эпох терпеть без улучшения

best_val_loss = float("inf")
epochs_no_improve = 0
history = {"train_loss": [], "train_acc": [], "val_loss": [], "val_acc": []}

start_time = time.time()

for epoch in range(1, EPOCHS + 1):
    train_loss, train_acc = train_epoch(model, train_loader, criterion, optimizer, device)
    val_loss,   val_acc   = val_epoch(model, val_loader, criterion, device)

    history["train_loss"].append(train_loss)
    history["train_acc"].append(train_acc)
    history["val_loss"].append(val_loss)
    history["val_acc"].append(val_acc)

    print(f"Epoch {epoch:2d}/{EPOCHS} | "
          f"train_loss={train_loss:.4f} acc={train_acc:.4f} | "
          f"val_loss={val_loss:.4f} acc={val_acc:.4f}")

    # Чекпоинт: сохраняем лучшую модель
    if val_loss < best_val_loss:
        best_val_loss = val_loss
        epochs_no_improve = 0
        torch.save(model.state_dict(), "models/v0.5/best.pt")
    else:
        epochs_no_improve += 1
        if epochs_no_improve >= PATIENCE:
            print(f"\nEarly stopping на эпохе {epoch} (нет улучшений {PATIENCE} эпох)")
            break

elapsed = time.time() - start_time
print(f"\nВремя обучения: {elapsed:.1f} сек")
print(f"Лучший val_loss: {best_val_loss:.4f}")
print()


# ============================================================
# ЧАСТЬ 6. Загружаем лучший чекпоинт и проверяем
# ============================================================
print("=" * 60)
print("ЧАСТЬ 6. Проверка лучшего чекпоинта")
print("=" * 60)

model.load_state_dict(torch.load("models/v0.5/best.pt"))
final_val_loss, final_val_acc = val_epoch(model, val_loader, criterion, device)

print(f"Лучшая модель на val:")
print(f"  val_loss = {final_val_loss:.4f}")
print(f"  val_acc  = {final_val_acc:.4f} ({final_val_acc*100:.2f}%)")
print()


# ============================================================
# ЧАСТЬ 7. Графики
# ============================================================
print("=" * 60)
print("ЧАСТЬ 7. Графики обучения")
print("=" * 60)

fig, axes = plt.subplots(1, 2, figsize=(12, 5))

# Loss
axes[0].plot(history["train_loss"], label="train", linewidth=2)
axes[0].plot(history["val_loss"],   label="val",   linewidth=2)
axes[0].set_xlabel("Epoch")
axes[0].set_ylabel("Loss")
axes[0].set_title("Loss: train vs val")
axes[0].legend()
axes[0].grid(alpha=0.3)

# Accuracy
axes[1].plot(history["train_acc"], label="train", linewidth=2)
axes[1].plot(history["val_acc"],   label="val",   linewidth=2)
axes[1].set_xlabel("Epoch")
axes[1].set_ylabel("Accuracy")
axes[1].set_title("Accuracy: train vs val")
axes[1].legend()
axes[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig("logs/day/romul_v0_5_curves.png", dpi=100)
plt.close()
print("График: logs/day/romul_v0_5_curves.png")
print()


# ============================================================
# ЧАСТЬ 8. Сохранение отчёта
# ============================================================
report = {
    "version": "v0.5",
    "task": "MNIST",
    "architecture": "784 -> 128 -> 64 -> 10 (MLP)",
    "batch_size": BATCH_SIZE,
    "optimizer": "Adam",
    "lr": 1e-3,
    "weight_decay": 1e-5,
    "dropout": 0.2,
    "epochs_run": len(history["train_loss"]),
    "best_val_loss": float(best_val_loss),
    "final_val_acc": float(final_val_acc),
    "training_time_sec": round(elapsed, 2),
    "total_params": total_params,
    "history": history,
}
with open("logs/day/romul_v0_5_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("Отчёт: logs/day/romul_v0_5_report.json")

print()
print("=" * 60)
print("Romul v0.5 — учится стабильно.")
print("=" * 60)