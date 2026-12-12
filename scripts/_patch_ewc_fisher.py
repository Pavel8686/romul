# G:\Romul\scripts\_patch_ewc_fisher.py
"""EWC.compute_fisher: универсальный (MLP: model(x, y), HF: model(input_ids, ...))."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "ewc.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4212"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Найти "for batch in dataloader:" ... до "for name, param in model.named_parameters():"
OLD = '''        for batch in dataloader:
            if count >= fisher_samples:
                break
            # Batch — dict или tuple
            if isinstance(batch, dict):
                input_ids = batch.get("input_ids")
                attention_mask = batch.get("attention_mask")
                labels = batch.get("labels")
            else:
                input_ids, labels = batch[0], batch[-1]
                attention_mask = None
            input_ids = input_ids.to(self.device)
            labels = labels.to(self.device)
            if attention_mask is not None:
                attention_mask = attention_mask.to(self.device)

            model.zero_grad()
            try:
                outputs = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
                loss = outputs.loss if hasattr(outputs, "loss") else outputs[0]
            except Exception as e:
                print(f"[EWC] forward error: {e}")
                continue
            loss.backward()

            for name, param in model.named_parameters():
                if param.requires_grad and param.grad is not None:
                    fisher[name] += param.grad.data.pow(2)
            count += 1'''

NEW = '''        for batch in dataloader:
            if count >= fisher_samples:
                break
            model.zero_grad()
            try:
                # V4.21.2: универсальный вызов (MLP / HF)
                if isinstance(batch, dict):
                    # HF: input_ids, attention_mask, labels
                    batch_gpu = {k: v.to(self.device) if hasattr(v, "to") else v
                                 for k, v in batch.items()}
                    outputs = model(**batch_gpu)
                    loss = outputs.loss if hasattr(outputs, "loss") else outputs[0]
                else:
                    # MLP: (x, y) — последний элемент labels
                    batch_gpu = tuple(v.to(self.device) if hasattr(v, "to") else v
                                      for v in batch)
                    if len(batch_gpu) >= 2:
                        outputs = model(batch_gpu[0], batch_gpu[-1])
                    else:
                        outputs = model(batch_gpu[0])
                    if hasattr(outputs, "loss"):
                        loss = outputs.loss
                    elif isinstance(outputs, tuple):
                        loss = outputs[0] if len(outputs) > 0 else outputs
                    else:
                        loss = outputs
            except Exception as e:
                print(f"[EWC] forward error: {e}")
                continue
            if loss is None or not hasattr(loss, "backward"):
                print(f"[EWC] no loss: {type(loss)}")
                continue
            loss.backward()

            for name, param in model.named_parameters():
                if param.requires_grad and param.grad is not None:
                    fisher[name] += param.grad.data.pow(2)
            count += 1'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — показать текущий compute_fisher:")
    import re
    m = re.search(r"def compute_fisher.*?return", text, re.DOTALL)
    if m:
        print(repr(m.group(0)[:1000]))
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: compute_fisher — универсальный")