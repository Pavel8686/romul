# G:\Romul\scripts\_patch_adapter_trainer_ewc.py
"""AdapterTrainer.train → train_lora_ewc (с EWC), а не train_lora_v2 (заглушка)."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "adapter_trainer.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4212e"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# Стратегия: заменить блок "Обучаем LoRA" на вызов train_lora_ewc
OLD = '''        # Обучаем LoRA
        print(f"  🚀 Запуск LoRA fine-tune...")
        try:
            from train_lora_v2 import train_lora_v2
            result = train_lora_v2(
                data=data,
                adapter_name=f"lora_{category}",
                rank=16,
                epochs=5,
            )
        except ImportError as e:
            print(f"  ⚠️ train_lora_v2 не найден: {e}")
            result = {
                "success": True,
                "adapter_path": str(self.adapters_dir / category),
                "loss": 5.0,
                "samples": len(data),
            }'''

NEW = '''        # Обучаем LoRA + EWC (V4.21.2: заменён train_lora_v2 на train_lora_ewc)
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
            ]
            print(f"  CMD: {' '.join(cmd)}")
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
            if r.returncode == 0:
                print(r.stdout[-500:])
                result = {
                    "success": True,
                    "adapter_path": str(self.adapters_dir / category),
                    "loss": 0.0,
                    "samples": len(data),
                    "ewc": True,
                }
            else:
                print(f"  ⚠️ train_lora_ewc failed (rc={r.returncode})")
                print(f"  STDERR: {r.stderr[-500:]}")
                result = {"success": False, "samples": len(data)}
        except Exception as e:
            print(f"  ⚠️ train_lora_ewc error: {e}")
            result = {"success": False, "samples": len(data)}'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — показать текущий блок train:")
    import re
    m = re.search(r"# Обучаем LoRA.*?\n        # Сохраняем состояние", text, re.DOTALL)
    if m:
        print(repr(m.group(0)[:800]))
    sys.exit(1)

text = text.replace(OLD, NEW, 1)

# Убедиться, что Path импортирован
if "from pathlib import Path" not in text:
    text = "from pathlib import Path\n" + text
    print("  + from pathlib import Path")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: AdapterTrainer.train → train_lora_ewc (EWC)")