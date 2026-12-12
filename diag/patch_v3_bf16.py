from pathlib import Path
p = Path(r"G:\Romul\scripts\sft_train_v3.py")
src = p.read_text(encoding="utf-8-sig")
if "_dt = torch.bfloat16" in src:
    print("already patched")
    raise SystemExit(0)
old = """    model = AutoModelForCausalLM.from_pretrained(MODEL, local_files_only=True)
    DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(DEV)"""
new = """    _dt = torch.bfloat16 if torch.cuda.is_available() else torch.float32
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, local_files_only=True, torch_dtype=_dt, device_map="auto")
    if torch.cuda.is_available():
        model.config.use_cache = False
    DEV = next(model.parameters()).device"""
if old not in src:
    print("ABORT: marker not found")
    raise SystemExit(2)
src = src.replace(old, new, 1)
compile(src, str(p), "exec")
p.write_text(src, encoding="utf-8")
print("patched bf16 path")
