"""
romul_v0_7_generate.py
Блок 7.3 — Генерация текста. Контейнер language. Финальная часть v0.7.

Задача: научить Romul писать сам.
Метод: авторегрессионная генерация — предсказать символ,
добавить его к контексту, сдвинуть окно, повторить.

Это тот же принцип, что у GPT, только в миниатюре.
"""

import torch
import torch.nn as nn
import json
import os

torch.manual_seed(42)
os.makedirs("logs/day", exist_ok=True)
os.makedirs("models/v0.7", exist_ok=True)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Устройство: {device}")
print()


# ============================================================
# ЧАСТЬ 1. Загрузка словаря и модели
# ============================================================
print("=" * 60)
print("ЧАСТЬ 1. Загрузка словаря и модели")
print("=" * 60)

with open("models/v0.7/vocab.json", "r", encoding="utf-8") as f:
    vocab_data = json.load(f)

stoi = vocab_data["stoi"]
itos = {int(k): v for k, v in vocab_data["itos"].items()}
vocab_size = vocab_data["vocab_size"]

CONTEXT = 8

class RomulLM(nn.Module):
    def __init__(self, vocab_size, embed_dim=32, hidden_size=64):
        super().__init__()
        self.embed = nn.Embedding(vocab_size, embed_dim)
        self.lstm = nn.LSTM(embed_dim, hidden_size, batch_first=True)
        self.fc = nn.Linear(hidden_size, vocab_size)

    def forward(self, x):
        e = self.embed(x)
        out, _ = self.lstm(e)
        return self.fc(out[:, -1, :])

model = RomulLM(vocab_size).to(device)
model.load_state_dict(torch.load("models/v0.7/lm_best.pt", map_location=device))
model.eval()

print(f"vocab_size = {vocab_size}")
print(f"CONTEXT = {CONTEXT}")
print(f"Модель загружена из models/v0.7/lm_best.pt")
print()


# ============================================================
# ЧАСТЬ 2. Функция генерации
# ============================================================
print("=" * 60)
print("ЧАСТЬ 2. Функция генерации")
print("=" * 60)

def encode(s):
    return [stoi[c] for c in s if c in stoi]

def decode(ids):
    return "".join(itos[i] for i in ids)

def generate(start_text, length=50, temperature=1.0, top_k=None):
    """
    Генерирует текст заданной длины.

    temperature: >1 — разнообразнее, <1 — скучнее, 1.0 — как есть.
    top_k: если задан — выбирать только из top-k вероятных символов.
    """
    # Стартовый контекст
    context = start_text[-CONTEXT:]  # берём последние CONTEXT символов
    ids = encode(context)

    # Если контекст короткий — дополняем пробелами
    if len(ids) < CONTEXT:
        ids = [stoi.get(" ", 0)] * (CONTEXT - len(ids)) + ids

    result = list(ids)

    with torch.no_grad():
        for _ in range(length):
            x = torch.tensor([result[-CONTEXT:]], dtype=torch.long).to(device)
            logits = model(x)[0]

            # Temperature
            logits = logits / temperature

            # Top-k фильтрация
            if top_k is not None:
                topk_vals, _ = torch.topk(logits, top_k)
                threshold = topk_vals[-1]
                logits[logits < threshold] = float("-inf")

            # Softmax → вероятности
            probs = torch.softmax(logits, dim=-1)

            # Сэмплирование (случайный выбор по вероятностям)
            next_id = torch.multinomial(probs, 1).item()
            result.append(next_id)

    # Убираем стартовый padding
    text = decode(result)
    return text

print("Функция generate() готова.")
print()


# ============================================================
# ЧАСТЬ 3. Демонстрация: разные старты
# ============================================================
print("=" * 60)
print("ЧАСТЬ 3. Romul пишет сам")
print("=" * 60)

starts = [
    "привет ",
    "я ром",
    "нейро",
    "мозг ",
    "учусь",
]

for start in starts:
    print(f"\nСтарт: {start!r}")
    print("-" * 50)
    generated = generate(start, length=40, temperature=0.8, top_k=5)
    print(generated.replace("\n", "⏎"))
    print()

print()


# ============================================================
# ЧАСТЬ 4. Влияние temperature
# ============================================================
print("=" * 60)
print("ЧАСТЬ 4. Влияние temperature")
print("=" * 60)

for temp in [0.3, 0.7, 1.0, 1.5]:
    print(f"\nTemperature = {temp}:")
    print("-" * 50)
    generated = generate("привет ", length=30, temperature=temp)
    print(generated.replace("\n", "⏎"))
    print()

print()


# ============================================================
# ЧАСТЬ 5. Влияние top_k
# ============================================================
print("=" * 60)
print("ЧАСТЬ 5. Влияние top_k")
print("=" * 60)

for k in [1, 3, 10]:
    print(f"\ntop_k = {k}:")
    print("-" * 50)
    generated = generate("привет ", length=30, temperature=1.0, top_k=k)
    print(generated.replace("\n", "⏎"))
    print()

print()


# ============================================================
# ЧАСТЬ 6. Сохранение примеров
# ============================================================
print("=" * 60)
print("ЧАСТЬ 6. Сохранение примеров генерации")
print("=" * 60)

examples = []
for start in starts:
    text = generate(start, length=40, temperature=0.8, top_k=5)
    examples.append({"start": start, "generated": text})

report = {
    "version": "v0.7.3",
    "task": "text_generation",
    "context": CONTEXT,
    "model_checkpoint": "models/v0.7/lm_best.pt",
    "examples": examples,
}
with open("logs/day/romul_v0_7_generate_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("Отчёт: logs/day/romul_v0_7_generate_report.json")

print()
print("=" * 60)
print("Romul v0.7.3 — пишет сам.")
print("=" * 60)