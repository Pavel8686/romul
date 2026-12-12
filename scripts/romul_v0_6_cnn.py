"""
romul_v0_6_cnn.py
Блок 6 — CNN на MNIST. Контейнер reasoning. Версия Romul v0.6.

Задача: обучить свёрточную сеть на MNIST и сравнить с MLP (v0.5).
Ожидаем: точность выше 98.5% при меньшем числе параметров.
"""

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
import matplotlib.pyplot as plt
import os
import json
import time

torch.manual_seed(42)
os.makedirs("logs/day", exist_ok=True)
os.makedirs("models/v0.6", exist_ok=True)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Устройство: {device}")
print()

# ============================================================
# ЧАСТЬ 1. Данные
# ============================================================
print("=" * 60)
print("ЧАСТЬ 1. Загрузка MNIST")
print("=" * 60)

transform = transforms.Compose([
    transforms.ToTensor(),
    transforms.Normalize((0.1307,), (0.3081,)),
])

train_ds = datasets.MNIST("data/mnist", train=True,  download=True, transform=transform)
val_ds   = datasets.MNIST("data/mnist", train=False, download=True, transform=transform)

BATCH_SIZE = 64
train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True,  num_workers=0)
val_loader   = DataLoader(val_ds,   batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

print(f"Train: {len(train_ds)}, Val: {len(val_ds)}")
print(f"BATCH_SIZE = {BATCH_SIZE}")
print()


# ============================================================
# ЧАСТЬ 2. CNN модель
# ============================================================
print("=" * 60)
print("ЧАСТЬ 2. CNN модель")
print("=" * 60)

class RomulCNN(nn.Module):
    def __init__(self):
        super().__init__()
        # Вход: (B, 1, 28, 28)
        self.features = nn.Sequential(
            # Свёртка 1: 1 -> 16 каналов, ядро 3x3
            nn.Conv2d(1, 16, kernel_size=3, padding=1),   # (B, 16, 28, 28)
            nn.ReLU(),
            nn.MaxPool2d(2),                              # (B, 16, 14, 14)

            # Свёртка 2: 16 -> 32 канала
            nn.Conv2d(16, 32, kernel_size=3, padding=1),  # (B, 32, 14, 14)
            nn.ReLU(),
            nn.MaxPool2d(2),                              # (B, 32, 7, 7)
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),                                 # (B, 32*7*7)
            nn.Linear(32 * 7 * 7, 128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 10),
        )

    def forward(self, x):
        x = self.features(x)
        x = self.classifier(x)
        return x

model = RomulCNN().to(device)
print(model)

total_params = sum(p.numel() for p in model.parameters())
print(f"\nВсего параметров: {total_params:,}")
print(f"(у MLP v0.5 было 109,386)")
print()


# ============================================================
# ЧАСТЬ 3. Loss и оптимизатор
# ============================================================
criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-5)

print(f"Loss:      CrossEntropyLoss")
print(f"Optimizer: Adam (lr=1e-3, weight_decay=1e-5)")
print()


# ============================================================
# ЧАСТЬ 4. Train/val функции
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
# ЧАСТЬ 5. Обучение
# ============================================================
print("=" * 60)
print("ЧАСТЬ 5. Обучение")
print("=" * 60)

EPOCHS = 5  # CNN учится быстрее MLP
PATIENCE = 2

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

    if val_loss < best_val_loss:
        best_val_loss = val_loss
        epochs_no_improve = 0
        torch.save(model.state_dict(), "models/v0.6/cnn_best.pt")
    else:
        epochs_no_improve += 1
        if epochs_no_improve >= PATIENCE:
            print(f"\nEarly stopping на эпохе {epoch}")
            break

elapsed = time.time() - start_time
print(f"\nВремя обучения: {elapsed:.1f} сек")
print(f"Лучший val_loss: {best_val_loss:.4f}")
print()


# ============================================================
# ЧАСТЬ 6. Загрузка лучшего чекпоинта
# ============================================================
model.load_state_dict(torch.load("models/v0.6/cnn_best.pt"))
final_val_loss, final_val_acc = val_epoch(model, val_loader, criterion, device)

print("=" * 60)
print("ЧАСТЬ 6. Финальная оценка")
print("=" * 60)
print(f"val_loss = {final_val_loss:.4f}")
print(f"val_acc  = {final_val_acc:.4f} ({final_val_acc*100:.2f}%)")
print()


# ============================================================
# ЧАСТЬ 7. Графики
# ============================================================
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

axes[0].plot(history["train_loss"], label="train", linewidth=2)
axes[0].plot(history["val_loss"],   label="val",   linewidth=2)
axes[0].set_xlabel("Epoch")
axes[0].set_ylabel("Loss")
axes[0].set_title("CNN: Loss")
axes[0].legend()
axes[0].grid(alpha=0.3)

axes[1].plot(history["train_acc"], label="train", linewidth=2)
axes[1].plot(history["val_acc"],   label="val",   linewidth=2)
axes[1].set_xlabel("Epoch")
axes[1].set_ylabel("Accuracy")
axes[1].set_title("CNN: Accuracy")
axes[1].legend()
axes[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig("logs/day/romul_v0_6_cnn_curves.png", dpi=100)
plt.close()
print(f"График: logs/day/romul_v0_6_cnn_curves.png")
print()


# ============================================================
# ЧАСТЬ 8. Сохранение отчёта
# ============================================================
report = {
    "version": "v0.6",
    "architecture": "CNN",
    "task": "MNIST",
    "layers": "Conv(1->16,k3) -> ReLU -> Pool(2) -> Conv(16->32,k3) -> ReLU -> Pool(2) -> Flatten -> Linear(1568->128) -> ReLU -> Dropout(0.3) -> Linear(128->10)",
    "batch_size": BATCH_SIZE,
    "optimizer": "Adam",
    "lr": 1e-3,
    "epochs_run": len(history["train_loss"]),
    "best_val_loss": float(best_val_loss),
    "final_val_acc": float(final_val_acc),
    "training_time_sec": round(elapsed, 2),
    "total_params": total_params,
    "comparison_v0_5_mlp": {
        "mlp_val_acc": 0.9801,
        "mlp_params": 109386,
        "cnn_val_acc": float(final_val_acc),
        "cnn_params": total_params,
    },
    "history": history,
}
with open("logs/day/romul_v0_6_cnn_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("Отчёт: logs/day/romul_v0_6_cnn_report.json")

print()
print("=" * 60)
print("Romul v0.6 — CNN обучен.")
print("=" * 60)