# -*- coding: utf-8 -*-
import json, re, hashlib, random, sys
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(r"G:\Romul")
F = ROOT / "data" / "replay_buffer.jsonl"
OUT = ROOT / "data" / "lora_v2"; OUT.mkdir(parents=True, exist_ok=True)

rows = []
with F.open(encoding="utf-8", errors="replace") as fh:
    for line in fh:
        try: rows.append(json.loads(line))
        except Exception: pass

MARK = re.compile(r"###ORACLE###.*", re.DOTALL)
ISIN = re.compile(r"\bRU[A-Z0-9]{10}\b")

def kind_of(t):
    m = re.search(r"###ORACLE###\s*(\{.*)", t, re.DOTALL)
    if not m: return None
    try: return json.loads(m.group(1).splitlines()[0]).get("kind")
    except Exception: return None

raw_by_cat = Counter()
samples, skipped = [], Counter()
for r in rows:
    if not r.get("verified"):
        skipped["unverified"] += 1; continue
    raw = r.get("task") or ""
    cat = (r.get("category") or "?").lower()
    raw_by_cat[cat] += 1
    prompt = MARK.sub("", raw).strip()
    comp = (r.get("code") or "").strip() or (r.get("answer") or "").strip()
    if not prompt or not comp:
        skipped["empty"] += 1; continue
    if ISIN.search(prompt + comp):
        skipped["isin"] += 1; continue
    if "###ORACLE###" in prompt or '"answer"' in prompt:
        skipped["leak"] += 1; continue
    samples.append({"prompt": prompt, "completion": comp, "category": cat,
                    "kind": kind_of(raw) or (r.get("kind") or "text"),
                    "has_code": bool((r.get("code") or "").strip())})

# дедуп по промпту + детект конфликтующих ответов
by_prompt = defaultdict(set)
for s in samples:
    by_prompt[s["prompt"]].add(s["completion"])
conflicts = sum(1 for v in by_prompt.values() if len(v) > 1)

seen, uniq = set(), []
for s in samples:
    h = hashlib.sha256(s["prompt"].encode("utf-8")).hexdigest()
    if h in seen: continue
    seen.add(h); uniq.append(s)
samples = uniq

print("в буфере по категориям:", dict(raw_by_cat))
print("после срезки маркера и дедупа: %d" % len(samples))
print("по категориям:", dict(Counter(s["category"] for s in samples)))
print("конфликтующих ответов на один промпт: %d" % conflicts)
print("пропущено:", dict(skipped))

lp = sorted(len(s["prompt"]) for s in samples)
lt = sorted(len(s["prompt"]) + len(s["completion"]) for s in samples)
def pct(a, q): return a[min(len(a)-1, int(len(a)*q))]
print("\nвсего символов p50/p95/max: %d / %d / %d" % (pct(lt,.5), pct(lt,.95), lt[-1]))
rec = 128
while rec < pct(lt,.95)/2.5: rec *= 2
print("рекомендуемый max_length: %d" % rec)

# стратификация ПО КАТЕГОРИИ, минимум 1 в val
rnd = random.Random(42)
bycat = defaultdict(list)
for s in samples: bycat[s["category"]].append(s)
train, val = [], []
for cat, items in bycat.items():
    rnd.shuffle(items)
    n_val = max(1, int(round(len(items)*0.1)))
    n_val = min(n_val, max(0, len(items)-1))
    val.extend(items[:n_val]); train.extend(items[n_val:])
rnd.shuffle(train); rnd.shuffle(val)
print("\ntrain: %d %s" % (len(train), dict(Counter(s["category"] for s in train))))
print("val:   %d %s" % (len(val), dict(Counter(s["category"] for s in val))))

TPL = "### Задание\n{p}\n\n### Ответ\n{c}\n"
for name, data in (("train", train), ("val", val)):
    with (OUT / (name + ".jsonl")).open("w", encoding="utf-8") as fh:
        for s in data: fh.write(json.dumps(s, ensure_ascii=False) + "\n")
    with (OUT / (name + ".txt")).open("w", encoding="utf-8") as fh:
        for s in data: fh.write(TPL.format(p=s["prompt"], c=s["completion"]) + "\n")

meta = {"total": len(samples), "train": len(train), "val": len(val),
        "recommended_max_length": rec,
        "by_category": dict(Counter(s["category"] for s in samples)),
        "by_kind": dict(Counter(s["kind"] for s in samples)),
        "with_code": sum(1 for s in samples if s["has_code"]),
        "collapse_from_buffer": dict(raw_by_cat), "conflicts": conflicts, "seed": 42}
(OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

all_s = train + val
tp = {hashlib.sha256(s["prompt"].encode()).hexdigest() for s in train}
vp = {hashlib.sha256(s["prompt"].encode()).hexdigest() for s in val}
gates = {
  "no_oracle_leak": all("###ORACLE###" not in s["prompt"] for s in all_s),
  "no_answer_field_leak": all('"answer"' not in s["prompt"] for s in all_s),
  "no_isin": all(not ISIN.search(s["prompt"]+s["completion"]) for s in all_s),
  "no_train_val_overlap": len(tp & vp) == 0,
  "no_duplicates": len(tp | vp) == len(all_s),
  "no_conflicting_answers": conflicts == 0,
  "all_nonempty": all(s["prompt"].strip() and s["completion"].strip() for s in all_s),
  "val_has_all_categories": set(s["category"] for s in val) == set(s["category"] for s in samples),
  "split_complete": len(all_s) == len(samples),
  "files_written": all((OUT / f).exists() for f in
                       ("train.jsonl","val.jsonl","train.txt","val.txt","meta.json")),
}
print("\n--- GATES ---")
for k, v in gates.items():
    print(("  OK   " if v else "  FAIL ") + k)
if not all(gates.values()):
    print("\nEXPORT FAILED"); sys.exit(1)
print("\nEXPORT OK ->", OUT)
