import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if (_HERE / "scripts").is_dir():
    ROOT = _HERE
elif (_HERE.parent / "scripts").is_dir():
    ROOT = _HERE.parent
else:
    ROOT = _HERE
for _p in (str(ROOT), str(ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _set_limits():
    try:
        import resource
        mem = 1024 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
        resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    except Exception:
        pass


def run_local(code, test_code, timeout=60):
    if not code or not code.strip():
        return {"ok": False, "stdout": "", "stderr": "",
                "error": "empty code", "elapsed": 0.0}
    t0 = time.time()
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(suffix=".py", prefix="romul_eval_")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(code + "\n\n" + test_code)
        cmd = [sys.executable, "-m", "pytest", tmp,
               "--tb=short", "-q", "-p", "no:cacheprovider"]
        pre = _set_limits if os.name == "posix" else None
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout, encoding="utf-8",
                              errors="replace", preexec_fn=pre)
        elapsed = round(time.time() - t0, 2)
        ok = proc.returncode == 0
        full = (proc.stdout or "") + "\n" + (proc.stderr or "")
        return {"ok": ok, "stdout": (proc.stdout or "").strip(),
                "stderr": (proc.stderr or "").strip(),
                "error": None if ok else full.strip()[:1000],
                "elapsed": elapsed}
    except subprocess.TimeoutExpired:
        return {"ok": False, "stdout": "", "stderr": "",
                "error": "timeout (%ds)" % timeout,
                "elapsed": float(timeout)}
    except Exception as e:
        return {"ok": False, "stdout": "", "stderr": "",
                "error": "%s: %s" % (type(e).__name__, e),
                "elapsed": round(time.time() - t0, 2)}
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except Exception:
                pass


def _parse_trim(src):
    lines = src.splitlines()
    try:
        return ast.parse(src), src
    except SyntaxError:
        pass
    for i in range(len(lines), 0, -1):
        cand = "\n".join(lines[:i])
        try:
            return ast.parse(cand), cand
        except SyntaxError:
            continue
    return None, src


def _ast_code(src):
    tree, cand = _parse_trim(src)
    if tree is None:
        return src
    lines = cand.splitlines()
    keep = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
            ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign,
            ast.AugAssign)
    segs = []
    for node in tree.body:
        if isinstance(node, keep):
            start = node.lineno
            dec = getattr(node, "decorator_list", [])
            if dec:
                start = min(d.lineno for d in dec)
            end = node.end_lineno or start
            segs.append("\n".join(lines[start - 1:end]))
    if segs:
        return "\n\n".join(segs)
    return cand


def extract_code(text):
    if not text:
        return ""
    fences = re.findall(r"```(?:python|py)?\s*(.*?)```", text, re.S)
    if fences:
        code = "\n\n".join(f.strip() for f in fences)
        return _ast_code(code)
    m = re.search(r"(?m)^(def |class |import |from )", text)
    if m:
        return _ast_code(text[m.start():].strip())
    return _ast_code(text.strip())


CYR = "".join(chr(c) for c in range(0x410, 0x450)) + chr(0x401) + chr(0x451)
FIRST = "A-Za-z_" + CYR
CONT = FIRST + "0-9"
PARAM = re.compile("([" + FIRST + "][" + CONT + "]*)"
                   + r"\s*=\s*(-?\d+(?:\.\d+)?)")
ALIAS = {"ВВП": "nom", "дефлятор": "df", "реальный": "real",
         "прошлый": "p0", "текущий": "p1"}


def parse_params(text):
    out = {}
    for m in PARAM.finditer(text or ""):
        k = m.group(1)
        if k not in out:
            out[k] = float(m.group(2))
    for k in list(out.keys()):
        if k in ALIAS:
            out.setdefault(ALIAS[k], out[k])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=str(ROOT / "models" / "Qwen2.5-Coder-32B-Instruct"))
    ap.add_argument("--adapter", default=str(ROOT / "adapters" / "best"))
    ap.add_argument("--eval_set", default=str(ROOT / "eval_set_v1.json"))
    ap.add_argument("--out", default=str(ROOT / "results" / "student32_eval.json"))
    ap.add_argument("--runner", default="auto", choices=["auto", "docker", "local"])
    ap.add_argument("--max_new", type=int, default=384)
    ap.add_argument("--load_4bit", action="store_true")
    ap.add_argument("--chat_template", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    A = ap.parse_args()

    from scripts.strong_test_generator import StrongTestGenerator
    from scripts.macro_oracle import MacroOracle, SPECS as MSPECS
    stg = StrongTestGenerator()
    mo = MacroOracle()

    if A.selftest:
        print("=== EVAL SELFTEST (no model) ===")
        fails = []
        c1 = extract_code("```python\ndef add(a,b):\n    return a+b\n```")
        c2 = extract_code("Here is code:\ndef add(a,b):\n    return a+b")
        c3 = extract_code("def add(a,b):\n    return a+b\nThis is explanation")
        if "def add" not in c1 or "def add" not in c2 or "def add" not in c3:
            fails.append("extract_code")
        if "explanation" in c3:
            fails.append("extract_code_trailing_prose")
        t = mo.generate_task(kind="real_gdp", seed=4242)
        p = parse_params(t["question"])
        exp = float(MSPECS["real_gdp"]["ans"](p))
        if abs(exp - float(t["answer"])) > max(1e-4, 1e-4 * abs(exp)):
            fails.append("parse_params/reconstruct")
        r1 = run_local("def add(a,b):\n    return a+b\n",
                       "def test_add():\n    assert add(2,3)==5\n", timeout=30)
        r2 = run_local("def add(a,b):\n    return a-b\n",
                       "def test_add():\n    assert add(2,3)==5\n", timeout=30)
        r3 = run_local("def add(a,b):\n    return a+b\n",
                       "def test_add():\n    while True:\n        pass\n", timeout=5)
        if not r1["ok"] or r2["ok"] or r3["ok"]:
            fails.append("run_local")
        print("  extract_code:", "OK" if "extract_code" not in fails else "FAIL")
        print("  trailing_prose:", "OK" if "extract_code_trailing_prose" not in fails else "FAIL")
        print("  macro parse:", "OK" if "parse_params/reconstruct" not in fails else "FAIL")
        print("  run_local:", "OK" if "run_local" not in fails else "FAIL")
        print("EVAL SELFTEST:", "PASS" if not fails else "FAIL " + str(fails))
        raise SystemExit(0 if not fails else 3)

    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    from peft import PeftModel
    from scripts.sandbox_docker import run_in_docker
    has_docker = shutil.which("docker") is not None
    if A.runner == "docker":
        runner = run_in_docker
    elif A.runner == "local":
        runner = run_local
    else:
        runner = run_in_docker if has_docker else run_local
    print("runner:", runner.__name__, "| docker present:", has_docker)
    print("=" * 70)
    print("STUDENT EXAM ON EVAL_SET")
    print("=" * 70)
    print("base:", A.base)
    print("adapter:", A.adapter)
    print("load_4bit:", A.load_4bit)
    tok = AutoTokenizer.from_pretrained(A.base, local_files_only=True,
                                        clean_up_tokenization_spaces=False)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    if A.load_4bit:
        from transformers import BitsAndBytesConfig
        bnb = BitsAndBytesConfig(load_in_4bit=True,
                                 bnb_4bit_quant_type="nf4",
                                 bnb_4bit_compute_dtype=torch.bfloat16,
                                 bnb_4bit_use_double_quant=True)
        model = AutoModelForCausalLM.from_pretrained(
            A.base, quantization_config=bnb, device_map="auto",
            local_files_only=True, torch_dtype=torch.bfloat16)
    else:
        model = AutoModelForCausalLM.from_pretrained(
            A.base, local_files_only=True, torch_dtype=torch.bfloat16,
            device_map="auto")
    use_adapter = A.adapter and A.adapter.lower() not in ("none", "base")
    if use_adapter:
        model = PeftModel.from_pretrained(model, A.adapter)
    model.eval()
    model.config.use_cache = True

    def gen(prompt):
        if A.chat_template:
            ids = tok.apply_chat_template(
                [{"role": "user", "content": prompt}],
                add_generation_prompt=True, return_tensors="pt").to(model.device)
        else:
            ids = tok(prompt, return_tensors="pt")["input_ids"].to(model.device)
        with torch.no_grad():
            out = model.generate(ids, max_new_tokens=A.max_new,
                                 do_sample=False, pad_token_id=tok.pad_token_id)
        return tok.decode(out[0][ids.shape[1]:], skip_special_tokens=True)

    def wilson(k, n):
        if n == 0:
            return 0.0, 0.0
        z = 1.96
        p = k / n
        d = 1 + z * z / n
        c = (p + z * z / (2 * n)) / d
        h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
        return max(0, c - h), min(1, c + h)

    es = json.loads(Path(A.eval_set).read_text(encoding="utf-8-sig"))
    rows = es["rows"]
    print("eval rows:", len(rows))
    t0 = time.time()
    results = []
    ok_c = n_c = ok_f = n_f = 0
    for i, r in enumerate(rows):
        cat = r.get("category")
        prompt = r["prompt"]
        raw = gen(prompt)
        if cat == "coding":
            code = extract_code(raw)
            tests = stg.generate(code, prompt)
            if not tests:
                ok, why = False, "no_tests"
            else:
                d = runner(code, tests, timeout=90)
                ok = bool(d.get("ok"))
                why = (d.get("stderr") or d.get("error") or "")[:200]
            ok_c += 1 if ok else 0
            n_c += 1
            results.append({"category": "coding", "spec": r.get("spec"),
                            "ok": ok, "why": why,
                            "completion": raw[:400], "code": code[:400]})
        else:
            kind = r.get("kind") or r.get("spec")
            got = mo.extract_number(raw)
            sp = MSPECS.get(kind)
            if sp is None or "ans" not in sp:
                exp, why, ok = None, "no_spec", False
            else:
                try:
                    exp = float(sp["ans"](parse_params(prompt)))
                    tol = max(1e-4, 1e-4 * abs(exp))
                    ok = got is not None and abs(got - exp) <= tol
                    why = "ok" if ok else "mismatch"
                except Exception:
                    exp, why, ok = None, "param_fail", False
            ok_f += 1 if ok else 0
            n_f += 1
            results.append({"category": "finance", "kind": kind, "ok": ok,
                            "exp": exp, "got": got, "why": why,
                            "completion": raw[:400]})
        if (i + 1) % 10 == 0:
            print("  %d/%d coding=%d/%d fin=%d/%d" %
                  (i + 1, len(rows), ok_c, n_c, ok_f, n_f))
    elapsed = time.time() - t0
    lo_c, hi_c = wilson(ok_c, n_c)
    lo_f, hi_f = wilson(ok_f, n_f)
    by_spec_c = {}
    by_kind_f = {}
    for r in results:
        if r["category"] == "coding":
            s = r["spec"]
            by_spec_c.setdefault(s, [0, 0])
            by_spec_c[s][1] += 1
            by_spec_c[s][0] += 1 if r["ok"] else 0
        else:
            k = r["kind"]
            by_kind_f.setdefault(k, [0, 0])
            by_kind_f[k][1] += 1
            by_kind_f[k][0] += 1 if r["ok"] else 0
    print("")
    print("=" * 70)
    print("RESULTS")
    print("=" * 70)
    print("coding:  %d/%d = %.1f%%  CI95 [%.1f%%, %.1f%%]"
          % (ok_c, n_c, 100 * ok_c / max(n_c, 1), 100 * lo_c, 100 * hi_c))
    print("finance: %d/%d = %.1f%%  CI95 [%.1f%%, %.1f%%]"
          % (ok_f, n_f, 100 * ok_f / max(n_f, 1), 100 * lo_f, 100 * hi_f))
    print("")
    print("coding by spec:")
    for s in sorted(by_spec_c):
        k, n = by_spec_c[s]
        print("   %-24s %d/%d" % (s, k, n))
    print("")
    print("finance by kind:")
    for k in sorted(by_kind_f):
        ok, n = by_kind_f[k]
        print("   %-24s %d/%d" % (k, ok, n))
    print("")
    print("elapsed: %.1fs" % elapsed)
    report = {"base": A.base, "adapter": A.adapter, "runner": runner.__name__,
              "load_4bit": A.load_4bit, "chat_template": A.chat_template,
              "elapsed": elapsed,
              "coding": {"ok": ok_c, "total": n_c, "ci95": [lo_c, hi_c],
                         "by_spec": by_spec_c},
              "finance": {"ok": ok_f, "total": n_f, "ci95": [lo_f, hi_f],
                          "by_kind": by_kind_f},
              "results": results}
    Path(A.out).parent.mkdir(parents=True, exist_ok=True)
    Path(A.out).write_text(json.dumps(report, ensure_ascii=False, indent=1),
                           encoding="utf-8")
    print("report:", A.out)
    print("EXAM DONE")


if __name__ == "__main__":
    main()
