"""
train_lora.py
B24 — Обучение LoRA. Контейнер coding. Версия Romul v2.9.

Fine-tune rugpt3small на финансовых текстах через LoRA.
"""

import sys
import json
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch
from torch.utils.data import Dataset, DataLoader
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import LoraConfig, get_peft_model, TaskType


MODEL_NAME = "ai-forever/rugpt3small_based_on_gpt2"
MAX_LENGTH = 128
BATCH_SIZE = 2
EPOCHS = 3
LR = 1e-4
LORA_R = 8
LORA_ALPHA = 16
LORA_DROPOUT = 0.05


class TextDataset(Dataset):
    def __init__(self, texts, tokenizer, max_length=128):
        self.texts = texts
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        text = self.texts[idx]
        enc = self.tokenizer(
            text,
            truncation=True,
            max_length=self.max_length,
            padding="max_length",
            return_tensors="pt",
        )
        input_ids = enc["input_ids"].squeeze(0)
        attention_mask = enc["attention_mask"].squeeze(0)
        return {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
            "labels": input_ids.clone(),
        }


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    data_path = root / "data" / "lora_train.json"
    out_dir = root / "models" / "v2.9"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Обучение LoRA (rugpt3small)")
    print("=" * 60)
    print()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Устройство: {device}")
    print(f"Модель: {MODEL_NAME}")
    print(f"LoRA rank: {LORA_R}")
    print()

    # 1. Загрузка данных
    if not data_path.exists():
        print(f"Нет данных: {data_path}")
        print("Сначала запусти prepare_lora_data.py")
        sys.exit(1)

    with open(data_path, "r", encoding="utf-8") as f:
        texts = json.load(f)

    print(f"Текстов: {len(texts)}")
    print(f"Символов: {sum(len(t) for t in texts):,}")
    print()

    # Ограничиваем для CPU (быстро)
    texts = texts[:20]
    print(f"Используем: {len(texts)} текстов")
    print()

    # 2. Токенизатор и модель
    print("Загрузка модели...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(MODEL_NAME)
    model.to(device)

    # 3. LoRA
    print("Настройка LoRA...")
    lora_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=LORA_R,
        lora_alpha=LORA_ALPHA,
        lora_dropout=LORA_DROPOUT,
        target_modules=["c_attn"],  # для GPT2
        bias="none",
    )

    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()
    print()

    # 4. Датасет
    dataset = TextDataset(texts, tokenizer, max_length=MAX_LENGTH)
    loader = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=True)

    # 5. Обучение
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)

    print("Обучение...")
    model.train()
    start = time.time()

    for epoch in range(1, EPOCHS + 1):
        total_loss = 0
        for i, batch in enumerate(loader):
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            optimizer.zero_grad()
            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                labels=labels,
            )
            loss = outputs.loss
            loss.backward()
            optimizer.step()

            total_loss += loss.item()

            if (i + 1) % 5 == 0:
                print(f"  Epoch {epoch} | Batch {i+1}/{len(loader)} | "
                      f"Loss: {loss.item():.4f}")

        avg_loss = total_loss / len(loader)
        print(f"  Epoch {epoch} | Avg Loss: {avg_loss:.4f}")

    elapsed = time.time() - start
    print()
    print(f"Время обучения: {elapsed:.1f} сек")
    print()

    # 6. Сохранение
    lora_path = out_dir / "lora_finance"
    model.save_pretrained(str(lora_path))
    print(f"LoRA сохранён: {lora_path}")
    print()

    # 7. Отчёт
    report = {
        "version": "v2.9",
        "model": MODEL_NAME,
        "lora_r": LORA_R,
        "lora_alpha": LORA_ALPHA,
        "epochs": EPOCHS,
        "batch_size": BATCH_SIZE,
        "lr": LR,
        "texts": len(texts),
        "training_time_sec": round(elapsed, 2),
    }
    with open(out_dir / "lora_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"Отчёт: {out_dir / 'lora_report.json'}")
    print()
    print("=" * 60)
    print("LoRA обучен.")
    print("=" * 60)