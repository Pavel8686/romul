"""
romul_v0_7_lm.py
Блок 7.2 — Language modeling с контекстом. Контейнер language.

Задача: научить Romul предсказывать следующий символ
по окну из N предыдущих. LSTM даёт память о порядке.

Ожидание: loss < 1.0 (значительно лучше 7.1, где было 1.80).
"""

import torch
import torch.nn as nn
import numpy as np
import json
import os
import time
import matplotlib.pyplot as plt

torch.manual_seed(42)
np.random.seed(42)
os.makedirs("logs/day", exist_ok=True)
os.makedirs("models/v0.7", exist_ok=True)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Устройство: {device}")
print()


# ============================================================
# ЧАСТЬ 1. Загрузка корпуса и словаря
# ============================================================
print("=" * 60)
print("ЧАСТЬ 1. Загрузка корпуса и словаря")
print("=" * 60)

with open("data/corpus/corpus_v1.txt", "r", encoding="utf-8") as f:
    text = f.read()

with open("models/v0.7/vocab.json", "r", encoding="utf-8") as f:
    vocab_data = json.load(f)

stoi = vocab_data["stoi"]
itos = {int(k): v for k, v in vocab_data["itos"].items()}
vocab_size = vocab_data["vocab_size"]

print(f"Длина текста: {len(text)} символов")
print(f"vocab_size: {vocab_size}")
print()


# ============================================================
# ЧАСТЬ 2. Создание датасета с окнами
# ============================================================
print("=" * 60)
print("ЧАСТЬ 2. Датасет с окнами контекста")
print("=" * 60)

CONTEXT = 8  # сколько предыдущих символов видит модель

def encode(s):
    return [stoi[c] for c in s]

data_ids = encode(text)

# Создаём примеры: X = 8 символов, y = 9-й (следующий)
X_list, y_list = [], []
for i in range(len(data_ids) - CONTEXT):
    X_list.append(data_ids[i:i+CONTEXT])
    y_list.append(data_ids[i+CONTEXT])

X = torch.tensor(X_list, dtype=torch.long)
y = torch.tensor(y_list, dtype=torch.long)

print(f"CONTEXT = {CONTEXT}")
print(f"Всего примеров: {len(X)}")
print(f"X.shape = {X.shape}, y.shape = {y.shape}")

# Пример
sample_x = X[0].tolist()
sample_y = y[0].item()
print(f"\nПример 0:")
decoded_x = ''.join(itos[i] for i in sample_x)
decoded_y = itos[sample_y]
print(f"  X (контекст): {decoded_x!r}")
print(f"  y (цель):     {decoded_y!r}")
print()


# ============================================================
# ЧАСТЬ 3. Train/val split
# ============================================================
n = len(X)
n_train = int(0.85 * n)
X_train, y_train = X[:n_train], y[:n_train]
X_val,   y_val   = X[n_train:], y[n_train:]

print(f"Train: {len(X_train)}, Val: {len(X_val)}")
print()


# ============================================================
# ЧАСТЬ 4. Модель: Embedding -> LSTM -> Linear
# ============================================================
print("=" * 60)
print("ЧАСТЬ 4. Модель LSTM для языкового моделирования")
print("=" * 60)

class RomulLM(nn.Module):
    def __init__(self, vocab_size, embed_dim=32, hidden_size=64):
        super().__init__()
        self.embed = nn.Embedding(vocab_size, embed_dim)
        self.lstm = nn.LSTM(embed_dim, hidden_size, batch_first=True)
        self.fc = nn.Linear(hidden_size, vocab_size)

    def forward(self, x):
        # x: (B, CONTEXT)
        e = self.embed(x)                 # (B, CONTEXT, embed_dim)
        out, (h, c) = self.lstm(e)        # (B, CONTEXT, hidden)
        last = out[:, -1, :]              # (B, hidden) — последний шаг
        return self.fc(last)              # (B, vocab_size)

model = RomulLM(vocab_size, embed_dim=32, hidden_size=64).to(device)
print(model)

total_params = sum(p.numel() for p in model.parameters())
print(f"\nВсего параметров: {total_params:,}")
print()


# ============================================================
# ЧАСТЬ 5. Обучение
# ============================================================
print("=" * 60)
print("ЧАСТЬ 5. Обучение")
print("=" * 60)

X_train, y_train = X_train.to(device), y_train.to(device)
X_val,   y_val   = X_val.to(device),   y_val.to(device)

criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)

EPOCHS = 300
BATCH_SIZE = 32

history = {"train_loss": [], "val_loss": []}
best_val_loss = float("inf")
start_time = time.time()

for epoch in range(1, EPOCHS + 1):
    # Train
    model.train()
    perm = torch.randperm(len(X_train))
    train_loss_sum = 0.0
    for i in range(0, len(X_train), BATCH_SIZE):
        idx = perm[i:i+BATCH_SIZE]
        xb, yb = X_train[idx], y_train[idx]
        optimizer.zero_grad()
        logits = model(xb)
        loss = criterion(logits, yb)
        loss.backward()
        optimizer.step()
        train_loss_sum += loss.item() * len(idx)
    train_loss = train_loss_sum / len(X_train)

    # Val
    model.eval()
    with torch.no_grad():
        val_logits = model(X_val)
        val_loss = criterion(val_logits, y_val).item()

    history["train_loss"].append(train_loss)
    history["val_loss"].append(val_loss)

    if val_loss < best_val_loss:
        best_val_loss = val_loss
        torch.save(model.state_dict(), "models/v0.7/lm_best.pt")

    if epoch % 20 == 0 or epoch == 1:
        print(f"Epoch {epoch:3d}/{EPOCHS} | train={train_loss:.4f} | val={val_loss:.4f}")

elapsed = time.time() - start_time
print(f"\nВремя обучения: {elapsed:.1f} сек")
print(f"Лучший val_loss: {best_val_loss:.4f}")
print()


# ============================================================
# ЧАСТЬ 6. Проверка: предсказание следующего символа
# ============================================================
print("=" * 60)
print("ЧАСТЬ 6. Проверка: Romul предсказывает")
print("=" * 60)

model.load_state_dict(torch.load("models/v0.7/lm_best.pt"))
model.eval()

# Тестовые окна
test_inputs = [
    "привет м",   # ожидаем "и"
    "мир прив",   # ожидаем "е"
    "я ромул",    # ожидаем "\n" или " "
    "нейросет",   # ожидаем "ь"
    "учусь я",    # ожидаем "\n"
]

with torch.no_grad():
    for s in test_inputs:
        if len(s) < CONTEXT:
            s = s.rjust(CONTEXT, " ")
        s = s[-CONTEXT:]
        ids = torch.tensor([encode(s)], dtype=torch.long).to(device)
        logits = model(ids)
        probs = torch.softmax(logits, dim=-1)[0]
        top3 = torch.topk(probs, 3)
        top_chars = [(itos[idx.item()], round(p.item(), 3)) for p, idx in zip(top3.values, top3.indices)]
        print(f"  {s!r} -> топ-3: {top_chars}")

print()


# ============================================================
# ЧАСТЬ 7. График обучения
# ============================================================
fig, ax = plt.subplots(figsize=(10, 6))
ax.plot(history["train_loss"], label="train", linewidth=2)
ax.plot(history["val_loss"],   label="val",   linewidth=2)
ax.set_xlabel("Epoch")
ax.set_ylabel("Cross-Entropy Loss")
ax.set_title(f"Romul v0.7.2: Language Modeling (CONTEXT={CONTEXT})")
ax.legend()
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig("logs/day/romul_v0_7_lm_curves.png", dpi=100)
plt.close()
print("График: logs/day/romul_v0_7_lm_curves.png")
print()


# ============================================================
# ЧАСТЬ 8. Отчёт
# ============================================================
report = {
    "version": "v0.7.2",
    "task": "language_modeling_with_context",
    "context": CONTEXT,
    "vocab_size": vocab_size,
    "embed_dim": 32,
    "hidden_size": 64,
    "epochs": EPOCHS,
    "best_val_loss": float(best_val_loss),
    "training_time_sec": round(elapsed, 2),
    "total_params": total_params,
    "comparison_v0_7_1": {
        "v0_7_1_final_loss": 1.8023,
        "v0_7_2_best_val_loss": float(best_val_loss),
        "note": "v0.7.1 — без контекста, v0.7.2 — окно из 8 символов",
    },
}
with open("logs/day/romul_v0_7_lm_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("Отчёт: logs/day/romul_v0_7_lm_report.json")

print()
print("=" * 60)
print("Romul v0.7.2 — понимает контекст.")
print("=" * 60)