# G:\Romul\scripts\_patch_consolidate_merge.py
"""Core.consolidate: fine-tune на LoRA (не merge сначала), merge после."""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "core_v2.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4216m"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Найти блок consolidate (от "try:" до "except Exception as e:")
m = re.search(
    r"(        # LoRA \+ EWC → в ядро\n        try:\n)(.*?)(        except Exception as e:)",
    text, re.DOTALL,
)
if not m:
    print("ERROR: блок consolidate не найден")
    sys.exit(1)

NEW_BODY = '''        # LoRA + EWC → в ядро
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            from peft import PeftModel
            from scripts.ewc import EWC
            import torch
            from torch.utils.data import DataLoader, Dataset

            base_name = "ai-forever/rugpt3small_based_on_gpt2"
            print(f"[Core] consolidate {category}: load base + LoRA")
            tokenizer = AutoTokenizer.from_pretrained(base_name)
            if tokenizer.pad_token is None:
                tokenizer.pad_token = tokenizer.eos_token
            base = AutoModelForCausalLM.from_pretrained(base_name)
            # V4.21.6m: НЕ merge сразу — fine-tune на LoRA, merge после
            model = PeftModel.from_pretrained(base, str(adapter_path))
            # Разморозить LoRA-параметры (requires_grad=True)
            trainable = 0
            for name, p in model.named_parameters():
                if "lora" in name.lower():
                    p.requires_grad = True
                    trainable += p.numel()
                else:
                    p.requires_grad = False
            print(f"[Core] LoRA trainable: {trainable} params")

            # EWC (защита от забывания)
            ewc = EWC.load(str(ewc_path), model)
            print(f"[Core] EWC loaded: {ewc.stats()}")

            # Данные
            texts = [s.get("answer", "") for s in data if isinstance(s, dict)][:50]

            class TD(Dataset):
                def __init__(self, texts):
                    self.enc = tokenizer(texts, truncation=True, padding="max_length",
                                         max_length=128, return_tensors="pt")
                def __len__(self):
                    return self.enc["input_ids"].shape[0]
                def __getitem__(self, i):
                    return {"input_ids": self.enc["input_ids"][i],
                            "attention_mask": self.enc["attention_mask"][i],
                            "labels": self.enc["input_ids"][i]}

            loader = DataLoader(TD(texts), batch_size=4, shuffle=True)
            opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],
                                    lr=1e-5)
            model.train()
            total_loss = 0.0
            for epoch in range(1):
                for batch in loader:
                    opt.zero_grad()
                    out = model(**batch)
                    loss = out.loss + ewc.loss(model, lam=lam)
                    loss.backward()
                    opt.step()
                    total_loss += loss.item()
            avg_loss = total_loss / max(len(loader), 1)
            print(f"[Core] consolidate loss: {avg_loss:.4f}")

            # Merge LoRA в base (в ядро!)
            print("[Core] merge LoRA → core (in place)")
            model = model.merge_and_unload()

            # Сохранить consolidated-модель
            out_dir = self.models_dir / f"core_{category}"
            out_dir.mkdir(parents=True, exist_ok=True)
            model.save_pretrained(str(out_dir))
            tokenizer.save_pretrained(str(out_dir))
            print(f"[Core] core saved: {out_dir}")

            # Удалить временный адаптер (после консолидации — можно)
            shutil.rmtree(adapter_path)
            print(f"[Core] adapter removed (consolidated): {adapter_path}")

            if self.episodic:
                try:
                    self.episodic.add("consolidated", category=category,
                                      context={"loss": round(avg_loss, 4),
                                               "samples": len(texts),
                                               "trainable": trainable,
                                               "core_path": str(out_dir)},
                                      outcome=f"loss={avg_loss:.4f}")
                except Exception:
                    pass

            return {
                "success": True,
                "category": category,
                "loss": round(avg_loss, 4),
                "samples": len(texts),
                "trainable": trainable,
                "core_path": str(out_dir),
            }
'''

text = text[:m.start(2)] + NEW_BODY + text[m.end(2):]
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: consolidate — fine-tune на LoRA, merge после")