# G:\Romul\scripts\_patch_meta_critic_model_key.py
"""meta_critic: Embedder() → Embedder(model_key='large') для e5-base."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "meta_critic.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4211b"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

OLD = "self.embedder = Embedder()  # e5-base, 768 dim"
NEW = 'self.embedder = Embedder(model_key="large")  # e5-base, 768 dim'

if OLD not in text:
    print(f"НЕТ СОВПАДЕНИЙ: {OLD!r}")
    sys.exit(1)

text = text.replace(OLD, NEW, 1)
with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: meta_critic.Embedder → model_key='large' (e5-base)")