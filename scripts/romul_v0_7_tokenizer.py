"""
romul_v0_7_tokenizer.py
Блок 7.1 — Токенизация и эмбеддинги. Контейнер language. Версия Romul v0.7.

Задача:
1. Построить словарь символов из корпуса.
2. Превратить текст в последовательность чисел.
3. Обучить nn.Embedding — чтобы увидеть, как сеть учит "похожесть".
"""

import torch
import torch.nn as nn
import numpy as np
import os
import json
import matplotlib.pyplot as plt

torch.manual_seed(42)
np.random.seed(42)
os.makedirs("logs/day", exist_ok=True)
os.makedirs("models/v0.7", exist_ok=True)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Устройство: {device}")
print()


# ============================================================
# ЧАСТЬ 1. Загрузка корпуса
# ============================================================
print("=" * 60)
print("ЧАСТЬ 1. Загрузка корпуса")
print("=" * 60)

with open("data/corpus/corpus_v1.txt", "r", encoding="utf-8") as f:
    text = f.read()

print(f"Длина текста: {len(text)} символов")
print(f"Первые 100 символов:\n{text[:100]}")
print()


# ============================================================
# ЧАСТЬ 2. Построение словаря
# ============================================================
print("=" * 60)
print("ЧАСТЬ 2. Словарь символов")
print("=" * 60)

chars = sorted(list(set(text)))
vocab_size = len(chars)
stoi = {ch: i for i, ch in enumerate(chars)}  # string -> int
itos = {i: ch for ch, i in stoi.items()}      # int -> string

print(f"Уникальных символов: {vocab_size}")
print(f"Символы: {chars}")
print(f"Словарь (stoi): {stoi}")
print()

# Сохраняем словарь для будущих скриптов
with open("models/v0.7/vocab.json", "w", encoding="utf-8") as f:
    json.dump({"stoi": stoi, "itos": {str(k): v for k, v in itos.items()},
               "vocab_size": vocab_size}, f, ensure_ascii=False, indent=2)
print("Словарь сохранён: models/v0.7/vocab.json")
print()


# ============================================================
# ЧАСТЬ 3. Текст -> числа
# ============================================================
print("=" * 60)
print("ЧАСТЬ 3. Текст -> последовательность чисел")
print("=" * 60)

def encode(s):
    return [stoi[c] for c in s]

def decode(ids):
    return "".join([itos[i] for i in ids])

sample = "привет мир"
encoded = encode(sample)
decoded = decode(encoded)

print(f"Текст:     '{sample}'")
print(f"Encoded:   {encoded}")
print(f"Decoded:   '{decoded}'")
print(f"Совпадает: {sample == decoded}")
print()

# Весь корпус -> тензор
data_ids = torch.tensor(encode(text), dtype=torch.long)
print(f"Корпус как тензор: {data_ids.shape}")
print()


# ============================================================
# ЧАСТЬ 4. Модель с эмбеддингом
# ============================================================
print("=" * 60)
print("ЧАСТЬ 4. Модель с nn.Embedding")
print("=" * 60)

class RomulEmbed(nn.Module):
    """Простая модель: только эмбеддинг-слой.
    Задача обучения: предсказать следующий символ по предыдущему.
    Так сеть выучит осмысленные эмбеддинги символов.
    """
    def __init__(self, vocab_size, embed_dim):
        super().__init__()
        self.embed = nn.Embedding(vocab_size, embed_dim)
        self.fc = nn.Linear(embed_dim, vocab_size)

    def forward(self, x):
        # x: (B,) — последовательность id
        e = self.embed(x)          # (B, embed_dim)
        logits = self.fc(e)        # (B, vocab_size)
        return logits

model = RomulEmbed(vocab_size, embed_dim=16).to(device)
print(model)

total_params = sum(p.numel() for p in model.parameters())
print(f"\nВсего параметров: {total_params:,}")
print()


# ============================================================
# ЧАСТЬ 5. Обучение
# ============================================================
print("=" * 60)
print("ЧАСТЬ 5. Обучение (предсказание следующего символа)")
print("=" * 60)

# Вход: все символы кроме последнего. Цель: все символы кроме первого.
X = data_ids[:-1].to(device)
y = data_ids[1:].to(device)

criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=1e-2)

EPOCHS = 500
for epoch in range(1, EPOCHS + 1):
    model.train()
    optimizer.zero_grad()
    logits = model(X)
    loss = criterion(logits, y)
    loss.backward()
    optimizer.step()
    if epoch % 50 == 0 or epoch == 1:
        print(f"Epoch {epoch:3d}/{EPOCHS} | Loss = {loss.item():.4f}")

print()
torch.save(model.state_dict(), "models/v0.7/embed_best.pt")
print("Модель сохранена: models/v0.7/embed_best.pt")
print()


# ============================================================
# ЧАСТЬ 6. Анализ эмбеддингов
# ============================================================
print("=" * 60)
print("ЧАСТЬ 6. Что выучил эмбеддинг-слой")
print("=" * 60)

# Достаём матрицу эмбеддингов
with torch.no_grad():
    W = model.embed.weight.cpu().numpy()  # (vocab_size, embed_dim)

print(f"Матрица эмбеддингов: {W.shape}")
print()

# Считаем близость между некоторыми символами
def cosine(a, b):
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))

# Несколько пар для проверки
pairs = [
    ("а", "о"),   # гласные — должны быть похожи
    ("а", "б"),   # гласная vs согласная
    (" ", "е"),   # пробел vs буква
    ("п", "р"),   # частые буквы
]

print("Косинусная близость между символами:")
for c1, c2 in pairs:
    if c1 in stoi and c2 in stoi:
        sim = cosine(W[stoi[c1]], W[stoi[c2]])
        print(f"  '{c1}' vs '{c2}': {sim:+.4f}")
print()


# ============================================================
# ЧАСТЬ 7. Визуализация эмбеддингов (PCA)
# ============================================================
print("=" * 60)
print("ЧАСТЬ 7. Визуализация эмбеддингов")
print("=" * 60)

# Простая реализация PCA через SVD
W_centered = W - W.mean(axis=0, keepdims=True)
U, S, Vt = np.linalg.svd(W_centered, full_matrices=False)
W_2d = U[:, :2] * S[:2]   # (vocab_size, 2)

fig, ax = plt.subplots(figsize=(10, 8))
ax.scatter(W_2d[:, 0], W_2d[:, 1], alpha=0.5)
for i, ch in enumerate(chars):
    label = "SPACE" if ch == " " else ("NL" if ch == "\n" else ch)
    ax.annotate(label, (W_2d[i, 0], W_2d[i, 1]), fontsize=9)
ax.set_title("Эмбеддинги символов (PCA 2D)")
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig("logs/day/romul_v0_7_embeddings.png", dpi=100)
plt.close()
print("График: logs/day/romul_v0_7_embeddings.png")
print()


# ============================================================
# ЧАСТЬ 8. Отчёт
# ============================================================
report = {
    "version": "v0.7.1",
    "task": "tokenization + embeddings",
    "vocab_size": vocab_size,
    "embed_dim": 16,
    "epochs": EPOCHS,
    "final_loss": float(loss.item()),
    "total_params": total_params,
}
with open("logs/day/romul_v0_7_tokenizer_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("Отчёт: logs/day/romul_v0_7_tokenizer_report.json")

print()
print("=" * 60)
print("Romul v0.7.1 — токенизация и эмбеддинги готовы.")
print("=" * 60)