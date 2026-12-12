"""
train_lora_v2.py
V3.10.5 — Улучшенное обучение LoRA. Контейнер coding. Версия Romul v3.13.

Реальное обучение LoRA с улучшенными параметрами.
"""

import sys
import json
import time
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch
from torch.utils.data import Dataset, DataLoader
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import LoraConfig, get_peft_model, TaskType


MODEL_NAME = "ai-forever/rugpt3small_based_on_gpt2"


class TextDataset(Dataset):
    def __init__(self, texts, tokenizer, max_length=256):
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


def train_lora_v2(data, adapter_name="lora_finance", rank=16, epochs=10,
                  lr=1e-3, batch_size=2, max_length=256, root=None):
    """
    Улучшенное обучение LoRA.

    data: список текстов.
    adapter_name: имя адаптера.
    rank: LoRA rank.
    epochs: число эпох.
    """
    if root is None:
        root = Path(__file__).resolve().parent.parent
    root = Path(root)

    print("=" * 60)
    print(f"train_lora_v2: {adapter_name}")
    print("=" * 60)
    print(f"  Модель: {MODEL_NAME}")
    print(f"  LoRA rank: {rank}")
    print(f"  Эпохи: {epochs}")
    print(f"  Текстов: {len(data)}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"  Устройство: {device}")
    print()

    if len(data) < 10:
        print("  ⚠️ Слишком мало текстов")
        return {"success": False, "error": "too_few_texts"}

    # Ограничиваем для CPU
    if device.type == "cpu" and len(data) > 100:
        data = data[:100]
        print(f"  CPU: ограничено до {len(data)} текстов")

    print("  Загрузка модели...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(MODEL_NAME)
    model.to(device)

    print("  Настройка LoRA...")
    lora_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=rank,
        lora_alpha=rank * 2,
        lora_dropout=0.05,
        target_modules=["c_attn"],
        bias="none",
    )
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()
    print()

    # Датасет
    dataset = TextDataset(data, tokenizer, max_length=max_length)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    # Оптимизатор
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)

    # Обучение
    print("  Обучение...")
    start = time.time()
    losses = []

    for epoch in range(1, epochs + 1):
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
                print(f"    Epoch {epoch} | Batch {i+1}/{len(loader)} | Loss: {loss.item():.4f}")

        avg_loss = total_loss / len(loader)
        losses.append(avg_loss)
        print(f"  Epoch {epoch} | Avg Loss: {avg_loss:.4f}")

    elapsed = time.time() - start
    print(f"\n  Время: {elapsed:.1f} сек")
    print(f"  Финальный loss: {losses[-1]:.4f}")

    # Сохранение
    adapters_dir = root / "adapters" / adapter_name.replace("lora_", "")
    adapters_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(adapters_dir))
    print(f"  LoRA сохранён: {adapters_dir}")

    # Отчёт
    report = {
        "adapter": adapter_name,
        "model": MODEL_NAME,
        "rank": rank,
        "epochs": epochs,
        "texts": len(data),
        "final_loss": round(losses[-1], 4),
        "losses": [round(l, 4) for l in losses],
        "training_time_sec": round(elapsed, 1),
        "device": str(device),
        "timestamp": datetime.now().isoformat(),
    }
    with open(adapters_dir / "report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print()
    print("=" * 60)
    print("LoRA обучен.")
    print("=" * 60)

    return {
        "success": True,
        "adapter_name": adapter_name,
        "adapter_path": str(adapters_dir),
        "loss": round(losses[-1], 4),
        "losses": losses,
        "samples": len(data),
        "time_sec": round(elapsed, 1),
    }


if __name__ == "__main__":
    print("=" * 60)
    print("Тест train_lora_v2")
    print("=" * 60)

    # Тестовые данные
    test_data = [
        "Ключевая ставка ЦБ РФ влияет на курс рубля",
        "RSI показывает перекупленность актива",
        "MACD — трендовый индикатор",
        "Инфляция в России снизилась до 6.35%",
        "USD/RUB торгуется на уровне 83.23",
        "Курс евро вырос на 2% за неделю",
        "Инвестирование в облигации снижает риск",
        "Вклады выгодны при высокой ставке",
        "ЦБ повысил ставку до 14%",
        "Фондовый рынок показал рост",
    ] * 10  # 100 текстов

    result = train_lora_v2(
        data=test_data,
        adapter_name="lora_finance_v2",
        rank=16,
        epochs=3,  # для теста — 3
    )

    print()
    print(f"Результат: {result}")