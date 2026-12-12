from pathlib import Path
p = Path(r"G:\Romul\scripts\sft_train_v3.py")
src = p.read_text(encoding="utf-8-sig")
if "def resolve_tok(" in src:
    print("already patched")
    raise SystemExit(0)
lines = src.splitlines()


def find(pred, start=0):
    for i in range(start, len(lines)):
        if pred(lines[i]):
            return i
    return None


d0 = find(lambda s: s == "def decide(hist, patience):")
d1 = find(lambda s: s == "    return bi, best, stop", d0)
u0 = find(lambda s: s == "if A.unit_test:")
u1 = find(lambda s: s == "    raise SystemExit(0 if bad == 0 else 3)", u0)
if None in (d0, d1, u0, u1):
    print("ABORT: markers not found", d0, d1, u0, u1)
    raise SystemExit(2)
decide_block = lines[d0:d1 + 1]
unit_block = lines[u0:u1 + 1]
for a, b in sorted([(d0, d1), (u0, u1)], reverse=True):
    del lines[a:b + 1]
ins = find(lambda s: s.strip().startswith("% (EPOCHS, BS, GA, BS * GA"))
if ins is None:
    print("ABORT: config print not found")
    raise SystemExit(2)
HELP = [
 "",
 "",
 "def resolve_tok(model_path):",
 "    if DRY:",
 "        return model_path, False",
 "    if Path(model_path).exists():",
 "        return model_path, False",
 "    alt = ROOT / \"models\" / \"Qwen2.5-Coder-7B-Instruct\"",
 "    if alt.exists():",
 "        return str(alt), True",
 "    return model_path, False",
 "",
]
block = ["", ""] + decide_block + ["", ""] + unit_block + HELP
lines[ins + 1:ins + 1] = block
t0 = find(lambda s: s.startswith("tok = AutoTokenizer.from_pretrained(MODEL"))
if t0 is None:
    print("ABORT: tokenizer line not found")
    raise SystemExit(2)
NEW_TOK = [
 "TOK_SRC, tok_fb = resolve_tok(MODEL)",
 "if tok_fb:",
 "    print(\"NOTE: target absent locally; tokenizer from:\", TOK_SRC)",
 "tok = AutoTokenizer.from_pretrained(TOK_SRC, local_files_only=True,",
 "                                    clean_up_tokenization_spaces=False)",
]
lines[t0:t0 + 2] = NEW_TOK
g0 = find(lambda s: s == "t0 = time.time()")
GUARD = [
 "if not DRY and not Path(MODEL).exists():",
 "    print(\"ABORT: model path not found:\", MODEL)",
 "    print(\"Download weights first or pass --model.\")",
 "    raise SystemExit(2)",
 "",
]
lines[g0:g0] = GUARD
txt = "\n".join(lines) + "\n"
compile(txt, str(p), "exec")
p.write_text(txt, encoding="utf-8")
ls = txt.splitlines()
di = find(lambda s: s == "def decide(hist, patience):")
ui = find(lambda s: s == "if A.unit_test:")
ti = find(lambda s: s.startswith("TOK_SRC, tok_fb"))
si = find(lambda s: s == "if A.selftest:")
print("decide line:", di + 1, "| unit_test:", ui + 1)
print("tokenizer:", ti + 1, "| selftest:", si + 1)
print("order ok:", di < ui < ti < si)
print("compile OK, size:", p.stat().st_size)
