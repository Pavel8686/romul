"""
train_lm_bpe.py
B8 — Обучение языковой модели на BPE. Контейнер language. Версия Romul v1.8.

Модель: Embedding(500, 128) -> LSTM(128, 256) -> Linear(256, 500).
"""

import sys
import json
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from tokenizers import Tokenizer


CONTEXT = 16
EMBED_DIM = 128
HIDDEN_SIZE = 256
BATCH_SIZE = 128
EPOCHS = 30
LR = 1e-3


class RomulLM_BPE(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.embed = nn.Embedding(vocab_size, EMBED_DIM)
        self.lstm = nn.LSTM(EMBED_DIM, HIDDEN_SIZE, num_layers=1, batch_first=True)
        self.dropout = nn.Dropout(0.2)
        self.fc = nn.Linear(HIDDEN_SIZE, vocab_size)

    def forward(self, x):
        e = self.embed(x)
        out, _ = self.lstm(e)
        last = out[:, -1, :]
        last = self.dropout(last)
        return self.fc(last)


def make_dataset(token_ids, context=CONTEXT):
    """Создаёт X, y из последовательности id."""
    X, y = [], []
    for i in range(len(token_ids) - context):
        X.append(token_ids[i:i+context])
        y.append(token_ids[i+context])
    return torch.tensor(X, dtype=torch.long), torch.tensor(y, dtype=torch.long)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    corpus_path = root / "data" / "corpus" / "big" / "corpus.txt"
    tok_path = root / "models" / "v1.8" / "bpe_tokenizer.json"
    out_dir = root / "models" / "v1.8"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Обучение RomulLM_BPE")
    print("=" * 60)
    print()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Устройство: {device}")
    print()

    # 1. Загружаем токенизатор
    tokenizer = Tokenizer.from_file(str(tok_path))
    vocab_size = tokenizer.get_vocab_size()
    print(f"Vocab size: {vocab_size}")
    print()

    # 2. Читаем корпус и токенизируем
    print("Токенизация корпуса...")
    text = corpus_path.read_text(encoding="utf-8")
    print(f"  Символов: {len(text):,}")

    encoded = tokenizer.encode(text)
    token_ids = encoded.ids
    print(f"  Токенов: {len(token_ids):,}")
    print()

    # 3. Датасет
    print("Создание датасета...")
    X, y = make_dataset(token_ids)
    n = len(X)
    n_train = int(0.9 * n)
    X_train, y_train = X[:n_train], y[:n_train]
    X_val, y_val = X[n_train:], y[n_train:]
    print(f"  Train: {n_train:,} примеров")
    print(f"  Val:   {n - n_train:,} примеров")
    print()

    train_loader = DataLoader(TensorDataset(X_train, y_train), batch_size=BATCH_SIZE, shuffle=True)
    val_loader = DataLoader(TensorDataset(X_val, y_val), batch_size=BATCH_SIZE, shuffle=False)

    # 4. Модель
    model = RomulLM_BPE(vocab_size).to(device)
    total_params = sum(p.numel() for p in model.parameters())
    print(f"Параметров модели: {total_params:,}")
    print()

    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=LR)

    # 5. Обучение
    print("Обучение...")
    best_val = float("inf")
    history = {"train_loss": [], "val_loss": []}
    start = time.time()

    for epoch in range(1, EPOCHS + 1):
        model.train()
        train_loss_sum = 0
        for xb, yb in train_loader:
            xb, yb = xb.to(device), yb.to(device)
            optimizer.zero_grad()
            logits = model(xb)
            loss = criterion(logits, yb)
            loss.backward()
            optimizer.step()
            train_loss_sum += loss.item() * len(xb)
        train_loss = train_loss_sum / len(X_train)

        model.eval()
        val_loss_sum = 0
        with torch.no_grad():
            for xb, yb in val_loader:
                xb, yb = xb.to(device), yb.to(device)
                logits = model(xb)
                loss = criterion(logits, yb)
                val_loss_sum += loss.item() * len(xb)
        val_loss = val_loss_sum / len(X_val)

        history["train_loss"].append(train_loss)
        history["val_loss"].append(val_loss)

        if val_loss < best_val:
            best_val = val_loss
            torch.save(model.state_dict(), out_dir / "lm_bpe_best.pt")

        if epoch % 5 == 0 or epoch == 1:
            print(f"Epoch {epoch:2d}/{EPOCHS} | train={train_loss:.4f} | val={val_loss:.4f}")

    elapsed = time.time() - start
    print()
    print(f"Время: {elapsed:.1f} сек")
    print(f"Лучший val_loss: {best_val:.4f}")
    print()

    # 6. Генерация
    print("=" * 60)
    print("Генерация (тест)")
    print("=" * 60)

    model.load_state_dict(torch.load(out_dir / "lm_bpe_best.pt", map_location=device))
    model.eval()

    def generate(prompt, length=50, temperature=0.8):
        ids = tokenizer.encode(prompt).ids
        if not ids:
            ids = [0]
        with torch.no_grad():
            for _ in range(length):
                x = torch.tensor([ids[-CONTEXT:]], dtype=torch.long).to(device)
                logits = model(x)[0] / temperature
                probs = torch.softmax(logits, dim=-1)
                next_id = torch.multinomial(probs, 1).item()
                ids.append(next_id)
        return tokenizer.decode(ids)

    prompts = ["жил старик", "у самого синего", "привет мир", "Python"]
    for p in prompts:
        print(f"\nСтарт: {p!r}")
        print(f"  {generate(p, length=40, temperature=0.8)}")

    # 7. Отчёт
    report = {
        "version": "v1.8",
        "model": "RomulLM_BPE",
        "vocab_size": vocab_size,
        "embed_dim": EMBED_DIM,
        "hidden_size": HIDDEN_SIZE,
        "context": CONTEXT,
        "epochs": EPOCHS,
        "best_val_loss": float(best_val),
        "training_time_sec": round(elapsed, 2),
        "total_params": total_params,
        "history": history,
    }
    with open(out_dir / "lm_bpe_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print()
    print(f"Отчёт: {out_dir / 'lm_bpe_report.json'}")
    print()
    print("=" * 60)
    print("Модель обучена.")
    print("=" * 60)