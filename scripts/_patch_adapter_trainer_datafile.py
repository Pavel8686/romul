# G:\Romul\scripts\_patch_adapter_trainer_datafile.py
"""AdapterTrainer.train: сохранить data в JSONL и передать --data-file."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "adapter_trainer.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4212df"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Найти блок "Обучаем LoRA + EWC" и вставить data-file перед subprocess
OLD = '''        # Обучаем LoRA + EWC (V4.21.2: заменён train_lora_v2 на train_lora_ewc)
        print(f"  🚀 Запуск LoRA+EWC fine-tune...")
        try:
            import subprocess
            cmd = [
                sys.executable, "-X", "utf8",
                str(Path(_ROOT) / "scripts" / "train_lora_ewc.py"),
                "--category", category,
                "--epochs", "1",
                "--lam", "1000",
                "--out", str(self.adapters_dir / category),
            ]'''

NEW = '''        # Обучаем LoRA + EWC (V4.21.2: заменён train_lora_v2 на train_lora_ewc)
        print(f"  🚀 Запуск LoRA+EWC fine-tune...")
        # V4.21.2df: сохранить data в JSONL и передать --data-file
        data_file = self.adapters_dir / f"_data_{category}.jsonl"
        data_file.parent.mkdir(parents=True, exist_ok=True)
        with open(data_file, "w", encoding="utf-8") as f:
            for item in data:
                f.write(json.dumps({"answer": item if isinstance(item, str) else str(item)},
                                   ensure_ascii=False) + "\\n")
        print(f"  data-file: {data_file} ({len(data)} текстов)")
        try:
            import subprocess
            cmd = [
                sys.executable, "-X", "utf8",
                str(Path(_ROOT) / "scripts" / "train_lora_ewc.py"),
                "--category", category,
                "--epochs", "1",
                "--lam", "1000",
                "--data-file", str(data_file),
                "--out", str(self.adapters_dir / category),
            ]'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — показать текущий блок train:")
    import re
    m = re.search(r"# Обучаем LoRA.*?str\(self\.adapters_dir / category\),\n            \]", text, re.DOTALL)
    if m:
        print(repr(m.group(0)[:1000]))
    sys.exit(1)

text = text.replace(OLD, NEW, 1)

# Убедиться, что json импортирован
if not text.startswith("import json"):
    if "\nimport json" not in text[:500]:
        text = "import json\n" + text
        print("  + import json")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: AdapterTrainer.train → --data-file (200 текстов)")