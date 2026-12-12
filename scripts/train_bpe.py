"""
train_bpe.py
B8 — Обучение BPE-токенизатора. Контейнер language.

Обучает BPE на data/corpus/big/corpus.txt.
Сохраняет в models/v1.8/bpe_tokenizer.json.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tokenizers import Tokenizer
from tokenizers.models import BPE
from tokenizers.trainers import BpeTrainer
from tokenizers.pre_tokenizers import Whitespace


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    corpus_path = root / "data" / "corpus" / "big" / "corpus.txt"
    output_dir = root / "models" / "v1.8"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "bpe_tokenizer.json"

    print("=" * 60)
    print("Обучение BPE-токенизатора")
    print("=" * 60)
    print()

    # Проверка корпуса
    if not corpus_path.exists():
        print(f"Корпус не найден: {corpus_path}")
        sys.exit(1)

    with open(corpus_path, "r", encoding="utf-8") as f:
        text = f.read()
    print(f"Корпус: {len(text):,} символов")
    print()

    # Создаём BPE
    tokenizer = Tokenizer(BPE(unk_token="[UNK]"))
    tokenizer.pre_tokenizer = Whitespace()

    # Тренер
    trainer = BpeTrainer(
        vocab_size=500,
        special_tokens=["[UNK]", "[PAD]", "[BOS]", "[EOS]"],
        min_frequency=2,
        show_progress=True,
    )

    print("Обучение BPE...")
    tokenizer.train([str(corpus_path)], trainer)
    print()

    # Сохраняем
    tokenizer.save(str(output_path))
    print(f"Токенизатор сохранён: {output_path}")
    print()

    # Тест
    print("Тест токенизации:")
    tests = [
        "привет мир",
        "жил старик со своею старухой",
        "у самого синего моря",
        "Python — это язык программирования",
    ]
    for t in tests:
        encoded = tokenizer.encode(t)
        print(f"  '{t}'")
        print(f"    → {encoded.tokens}")
        print(f"    → {encoded.ids}")
        print()

    print(f"Размер словаря: {tokenizer.get_vocab_size()}")
    print()
    print("=" * 60)
    print("BPE обучен.")
    print("=" * 60)