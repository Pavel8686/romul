# G:\Romul\scripts\_patch_adapter_episodic.py
"""adapter_trainer.train: episodic.add('adapter_trained', ...)"""
import os, sys, re
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "adapter_trainer.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4213ad"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

if "episodic_memory" in text:
    print("SKIP: episodic_memory уже есть")
    sys.exit(0)

# Найти "self._save_state()" внутри train и вставить episodic.add ПЕРЕД
OLD = '''        self._save_state()

        print(f"  ✅ LoRA обучен: {category}")'''

NEW = '''        self._save_state()

        # V4.21.3: episodic — личная история
        try:
            from scripts.episodic_memory import EpisodicMemory
            EpisodicMemory().add(
                "adapter_trained", category=category,
                context={
                    "samples": len(data),
                    "loss": result.get("loss", 0),
                    "ewc": result.get("ewc", False),
                    "adapter_path": result.get("adapter_path", ""),
                },
                outcome=f"samples={len(data)}, loss={result.get('loss', 0)}",
            )
        except Exception as _e:
            print(f"[AdapterTrainer] episodic.add error: {_e}")

        print(f"  ✅ LoRA обучен: {category}")'''

if OLD not in text:
    print("НЕТ СОВПАДЕНИЙ — показать конец train:")
    m = re.search(r"self\._save_state\(\).*?LoRA обучен", text, re.DOTALL)
    if m:
        print(repr(m.group(0)[:500]))
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: adapter_trainer → episodic.add('adapter_trained')")