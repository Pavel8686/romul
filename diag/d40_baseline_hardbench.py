"""D40: Base model baseline on Hard Chains v1."""
import sys, json, re, time, argparse
from pathlib import Path
import requests

ROOT = Path(r"G:\Romul")
BENCH = ROOT / "data" / "eval" / "hard_chains_v1.jsonl"
OLLAMA_URL = "http://localhost:11434/api/generate"

def call_ollama(prompt, model, temp=0.1):
    try:
        r = requests.post(OLLAMA_URL, json={
            "model": model, "prompt": prompt, "stream": False,
            "options": {"temperature": temp, "num_predict": 1024}
        }, timeout=600)
        r.raise_for_status()
        return r.json().get("response", "")
    except Exception as e:
        return f"ERROR: {e}"

def extract_number(text):
    # Ищем явный маркер ОТВЕТ:
    m = re.search(r"ОТВЕТ:\s*([-+]?\d*\.\d+|\d+)", text, re.IGNORECASE)
    if m: return float(m.group(1))
    # Fallback: последнее число в тексте
    nums = re.findall(r"[-+]?\d*\.\d+|\d+", text)
    if nums: return float(nums[-1])
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen2.5-coder:32b")
    ap.add_argument("--limit", type=int, default=0, help="0 = all, or set N for quick test")
    args = ap.parse_args()

    print("=" * 70)
    print(f"D40 BASELINE HARD BENCH (model={args.model})")
    print("=" * 70)

    items = [json.loads(l) for l in BENCH.read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit > 0: items = items[:args.limit]

    results = {"pass": 0, "fail": 0, "error": 0, "by_kind": {}}
    t0 = time.time()

    for i, item in enumerate(items):
        kind = item.get("kind", "unknown")
        expected = float(item["expected"])
        
        # Zero-shot CoT prompt (тот же, что мы использовали для генерации трейсов)
        prompt = (
            f"Ты — макроэкономист. Реши задачу аккуратно, по шагам.\n"
            f"{item.get('instruction') or item.get('text', '')}\n"
            f"Сначала выпиши промежуточные вычисления. Затем на ПОСЛЕДНЕЙ строке напиши строго: ОТВЕТ: <число>."
        )
        
        raw = call_ollama(prompt, args.model)
        got = extract_number(raw)
        
        if got is None:
            status = "ERROR"
            results["error"] += 1
        elif abs(got - expected) <= max(1e-6, 0.01 * abs(expected)):
            status = "PASS"
            results["pass"] += 1
        else:
            status = "FAIL"
            results["fail"] += 1
            
        results["by_kind"].setdefault(kind, {"pass": 0, "fail": 0, "error": 0})
        results["by_kind"][kind][status.lower()] += 1
        
        print(f"[{i+1:3d}/{len(items)}] {kind:20s} | exp={expected:10.4f} | got={str(got):>10s} | {status}")

    elapsed = time.time() - t0
    print("\n" + "=" * 70)
    print(f"DONE in {elapsed:.1f}s")
    total = results["pass"] + results["fail"] + results["error"]
    if total > 0:
        print(f"Total: {total} | Pass: {results['pass']} ({results['pass']/total*100:.1f}%) | Fail: {results['fail']} | Error: {results['error']}")
        print("\nBy kind:")
        for k, v in results["by_kind"].items():
            t = v["pass"] + v["fail"] + v["error"]
            print(f"  {k:20s} : {v['pass']}/{t} passed")
    
    # Save report
    report_path = ROOT / "data" / "eval" / "baseline_report.json"
    report_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nReport saved to {report_path}")

if __name__ == "__main__":
    main()

