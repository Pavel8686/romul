"""
generate_bpe.py
B8.8 — Генерация текста через RomulLM_BPE. Контейнер language.

Переиспользуется в CLI и GUI.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch
import torch.nn as nn
from tokenizers import Tokenizer


CONTEXT = 16
EMBED_DIM = 128
HIDDEN_SIZE = 256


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


class BpeGenerator:
    """Генератор текста через BPE-модель."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)

        tok_path = self.root / "models" / "v1.8" / "bpe_tokenizer.json"
        model_path = self.root / "models" / "v1.8" / "lm_bpe_best.pt"

        if not tok_path.exists() or not model_path.exists():
            raise FileNotFoundError(
                f"Модель не найдена. Проверь: {tok_path}, {model_path}"
            )

        self.tokenizer = Tokenizer.from_file(str(tok_path))
        self.vocab_size = self.tokenizer.get_vocab_size()

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = RomulLM_BPE(self.vocab_size).to(self.device)
        self.model.load_state_dict(torch.load(model_path, map_location=self.device))
        self.model.eval()

    def generate(self, prompt, length=50, temperature=0.8, top_k=None):
        """Генерирует текст по стартовой фразе."""
        ids = self.tokenizer.encode(prompt).ids
        if not ids:
            ids = [self.tokenizer.token_to_id("[UNK]") or 0]

        with torch.no_grad():
            for _ in range(length):
                x = torch.tensor([ids[-CONTEXT:]], dtype=torch.long).to(self.device)
                logits = self.model(x)[0] / temperature

                if top_k is not None:
                    topk_vals, _ = torch.topk(logits, top_k)
                    threshold = topk_vals[-1]
                    logits[logits < threshold] = float("-inf")

                probs = torch.softmax(logits, dim=-1)
                next_id = torch.multinomial(probs, 1).item()
                ids.append(next_id)

        return self.tokenizer.decode(ids)


# Кэш глобального генератора (чтобы не грузить модель каждый раз)
_generator = None


def get_generator(root=None):
    """Возвращает singleton-генератор."""
    global _generator
    if _generator is None:
        _generator = BpeGenerator(root)
    return _generator


def generate(prompt, length=50, temperature=0.8, top_k=None, root=None):
    """Утилита для быстрого вызова."""
    gen = get_generator(root)
    return gen.generate(prompt, length=length, temperature=temperature, top_k=top_k)


if __name__ == "__main__":
    print("=" * 60)
    print("Тест BPE-генерации")
    print("=" * 60)
    print()

    gen = BpeGenerator()

    prompts = ["жил старик", "у самого синего", "тихий дон", "привет мир"]

    for p in prompts:
        print(f"Старт: {p!r}")
        print(f"  {gen.generate(p, length=40, temperature=0.8)}")
        print()

    print("=" * 60)
    print("BPE-генератор работает.")
    print("=" * 60)