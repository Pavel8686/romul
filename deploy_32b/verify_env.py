import torch
print("torch:", torch.__version__)
print("cuda:", torch.version.cuda)
print("arch list:", torch.cuda.get_arch_list())
ok = True
if torch.cuda.is_available():
    print("device:", torch.cuda.get_device_name(0))
    vram = torch.cuda.get_device_properties(0).total_memory / 2**30
    print("VRAM GB:", round(vram, 1))
    print("bf16:", torch.cuda.is_bf16_supported())
    if vram < 23:
        print("FAIL: need >=24GB for 32B QLoRA")
        ok = False
    if not torch.cuda.is_bf16_supported():
        print("FAIL: bf16 required")
        ok = False
else:
    print("CUDA NOT AVAILABLE")
    ok = False
try:
    import bitsandbytes as bnb
    print("bnb:", bnb.__version__)
except Exception as e:
    print("bnb missing:", e)
    ok = False
import transformers, peft, pytest
print("transformers:", transformers.__version__)
print("peft:", peft.__version__)
print("pytest:", pytest.__version__)
print("ENV CHECK:", "PASS" if ok else "FAIL")
