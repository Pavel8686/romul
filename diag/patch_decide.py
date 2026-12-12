from pathlib import Path
p = Path(r"G:\Romul\scripts\sft_train_v2.py")
src = p.read_text(encoding="utf-8-sig")
if "def decide(" in src:
    print("already patched")
    raise SystemExit(0)
lines = src.splitlines()

# 1. argparse flag
for i, ln in enumerate(lines):
    if ln.strip() == 'ap.add_argument("--selftest", action="store_true")':
        lines.insert(i + 1, 'ap.add_argument("--unit_test", action="store_true")')
        break

# 2. insert decide() before OUT.mkdir
FUNC = [
 "def decide(hist, patience):",
 "    best = float(\"inf\")",
 "    bi = -1",
 "    bad = 0",
 "    stop = False",
 "    for i, h in enumerate(hist):",
 "        e = h[\"eval_loss\"]",
 "        if e < best - 1e-6:",
 "            best = e",
 "            bi = i",
 "            bad = 0",
 "        else:",
 "            bad += 1",
 "            if bad >= patience:",
 "                stop = True",
 "                break",
 "    return bi, best, stop",
 "",
 "",
]
for i, ln in enumerate(lines):
    if ln.startswith("OUT.mkdir(parents=True, exist_ok=True)"):
        lines[i:i] = FUNC
        break

# 3. unit test block before model load
UT = [
 "if A.unit_test:",
 "    print(\"\")",
 "    print(\"=== UNIT TEST: decide() ===\")",
 "    cases = []",
 "    cases.append((\"monotone down\", [3.0, 2.5, 2.0], 2, 2, False))",
 "    cases.append((\"rise after min\", [3.0, 2.0, 2.2, 2.4], 2, 1, True))",
 "    cases.append((\"plateau\", [2.0, 2.0, 2.0], 2, 0, True))",
 "    cases.append((\"single epoch\", [2.0], 2, 0, False))",
 "    cases.append((\"recover within patience\", [3.0, 2.0, 2.1, 1.9], 2, 3, False))",
 "    cases.append((\"patience 1\", [3.0, 2.0, 2.1], 1, 1, True))",
 "    cases.append((\"noisy but improving\", [3.0, 2.9, 2.95, 2.8], 3, 3, False))",
 "    bad = 0",
 "    for name, seq, pat, want_i, want_stop in cases:",
 "        h = [{\"eval_loss\": v} for v in seq]",
 "        bi, bv, st = decide(h, pat)",
 "        ok = (bi == want_i) and (st == want_stop)",
 "        if not ok:",
 "            bad += 1",
 "        print(\"  %-24s best_i=%d stop=%-5s want_i=%d want_stop=%-5s %s\"",
 "              % (name, bi, st, want_i, want_stop, \"OK\" if ok else \"FAIL\"))",
 "    print(\"\")",
 "    print(\"UNIT TEST:\", \"PASS\" if bad == 0 else \"FAIL %d\" % bad)",
 "    raise SystemExit(0 if bad == 0 else 3)",
 "",
]
for i, ln in enumerate(lines):
    if ln.startswith("t0 = time.time()"):
        lines[i:i] = UT
        break

# 4. replace inline decision block with decide() call
start = None
for i, ln in enumerate(lines):
    if ln.strip() == "improved = ev_loss < best - 1e-6":
        start = i
        break
end = None
for j in range(start, min(len(lines), start + 25)):
    if lines[j].strip() == "break":
        end = j
        break
NEW = [
 "    hist.append({\"epoch\": ep, \"train_loss\": round(tr_loss, 5),",
 "                 \"eval_loss\": round(ev_loss, 5), \"steps\": steps,",
 "                 \"sec\": round(time.time() - te, 1)})",
 "    bi, bv, stop = decide(hist, A.patience)",
 "    improved = (bi == len(hist) - 1)",
 "    hist[-1][\"best\"] = improved",
 "    if improved:",
 "        best = bv",
 "        best_ep = ep",
 "        model.save_pretrained(str(OUT / \"best\"))",
 "    print(\"ep %d/%d train=%.4f eval=%.4f%s (%.1fs)\"",
 "          % (ep, EPOCHS, tr_loss, ev_loss, \" *\" if improved else \"\",",
 "             time.time() - te))",
 "    if stop:",
 "        print(\"early stop at epoch\", ep)",
 "        break",
]
lines[start:end + 1] = NEW
txt = "\n".join(lines) + "\n"
compile(txt, str(p), "exec")
p.write_text(txt, encoding="utf-8")
print("patched OK, size:", p.stat().st_size)
