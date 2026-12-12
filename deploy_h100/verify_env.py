import torch
print("torch:", torch.__version__)
print("cuda:", torch.version.cuda)
print("arch list:", torch.cuda.get_arch_list())
if torch.cuda.is_available():
    print("device:", torch.cuda.get_device_name(0))
    print("VRAM GB:", round(torch.cuda.get_device_properties(0).total_memory / 2**30, 1))
    print("bf16 supported:", torch.cuda.is_bf16_supported())
else:
    print("CUDA NOT AVAILABLE")
try:
    import bitsandbytes as bnb
    print("bnb:", bnb.__version__)
except Exception as e:
    print("bnb missing:", e)
import transformers, peft
print("transformers:", transformers.__version__)
print("peft:", peft.__version__)
