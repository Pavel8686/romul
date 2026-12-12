# G:\Romul\scripts\train_lora_ewc.py
"""LoRA + EWC: fine-tune с защитой старых весов.

Usage:
    python scripts/train_lora_ewc.py --category finance --epochs 3
"""
import sys, os, argparse
import sys, os
_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _root not in sys.path:
    sys.path.insert(0, _root)
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import torch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--category", default="finance")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--lam", type=float, default=1000.0, help="EWC lambda")
    parser.add_argument("--base-model", default="ai-forever/rugpt3small_based_on_gpt2")
    parser.add_argument("--out", default="models/v4.21/lora_ewc")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--data-file", default=None, help="JSONL с текстами (из AdapterTrainer)")
    args = parser.parse_args()

    print(f"[LoRA+EWC] category={args.category}, epochs={args.epochs}, lam={args.lam}")

    if args.dry_run:
        print("[LoRA+EWC] dry-run — проверка без обучения")
        return

    # 1. Загрузка base-модели + tokenizer
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from peft import LoraConfig, get_peft_model, TaskType
        from torch.utils.data import DataLoader, Dataset
    except ImportError as e:
        print(f"[LoRA+EWC] missing dependency: {e}")
        print("  pip install transformers peft")
        return

    print(f"[LoRA+EWC] loading base: {args.base_model}")
    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    base = AutoModelForCausalLM.from_pretrained(args.base_model)

    # 2. LoRA
    lora_config = LoraConfig(
    r=8, lora_alpha=16, target_modules=["c_attn"],
    lora_dropout=0.05, bias="none", task_type=TaskType.CAUSAL_LM,
    fan_in_fan_out=True,   # ← для Conv1D (GPT-2 c_attn)
    )
    model = get_peft_model(base, lora_config)
    model.print_trainable_parameters()

    # 3. Данные из data-file (AdapterTrainer) или ReplayBuffer
    samples = []
    if args.data_file:
        import json
        print(f"[LoRA+EWC] data-file: {args.data_file}")
        with open(args.data_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        item = json.loads(line)
                        if isinstance(item, str):
                            samples.append({"answer": item})
                        elif isinstance(item, dict):
                            samples.append(item)
                    except Exception as e:
                        print(f"  skip: {e}")
        print(f"[LoRA+EWC] samples from file: {len(samples)}")
    else:
        from scripts.replay_buffer import ReplayBuffer
        rb = ReplayBuffer()
        samples = rb.sample(category=args.category, n=100) if hasattr(rb, "sample") else []
        print(f"[LoRA+EWC] samples from replay: {len(samples)}")
    if not samples:
        print(f"[LoRA+EWC] нет данных для {args.category}")
        return

    class TextDataset(Dataset):
        def __init__(self, texts, tokenizer, max_len=128):
            self.enc = tokenizer(texts, truncation=True, padding="max_length",
                                 max_length=max_len, return_tensors="pt")
        def __len__(self):
            return self.enc["input_ids"].shape[0]
        def __getitem__(self, i):
            return {"input_ids": self.enc["input_ids"][i],
                    "attention_mask": self.enc["attention_mask"][i],
                    "labels": self.enc["input_ids"][i]}

    texts = []
    for s in samples:
        if isinstance(s, dict):
            t = s.get("answer") or s.get("text") or s.get("prompt") or ""
        else:
            t = str(s)
        if t:
            texts.append(t)
    print(f"[LoRA+EWC] texts: {len(texts)}")
    if not texts:
        print("[LoRA+EWC] пустые texts")
        return
    ds = TextDataset(texts, tokenizer)
    loader = DataLoader(ds, batch_size=4, shuffle=True)

    # 4. EWC на ДО обучения
    from scripts.ewc import EWC
    print("[LoRA+EWC] compute Fisher...")
    ewc = EWC(model, dataloader=loader, fisher_samples=20)
    print(f"[LoRA+EWC] fisher stats: {ewc.stats()}")

    # 5. Fine-tune с EWC
    opt = torch.optim.AdamW(model.parameters(), lr=1e-4)
    model.train()
    for epoch in range(args.epochs):
        total = 0.0
        for batch in loader:
            opt.zero_grad()
            out = model(**batch)
            loss = out.loss + ewc.loss(model, lam=args.lam)
            loss.backward()
            opt.step()
            total += loss.item()
        print(f"[LoRA+EWC] epoch {epoch+1}/{args.epochs}: loss={total/len(loader):.4f}")

    # 6. Сохранить
    os.makedirs(args.out, exist_ok=True)
    model.save_pretrained(args.out)
    ewc.save(os.path.join(args.out, "ewc.pt"))
    print(f"[LoRA+EWC] saved: {args.out}")


if __name__ == "__main__":
    main()
