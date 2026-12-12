try:
    import _tee
except Exception:
    pass
import sys
import json
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts.strong_test_generator import SPECS, TASKS, StrongTestGenerator
from scripts.sandbox_docker import run_in_docker
from scripts.macro_oracle import MacroOracle
OUT = ROOT / "data" / "eval"
OUT.mkdir(parents=True, exist_ok=True)
print("=" * 70)
print("C4a EVAL SET BUILD + CONTROL VALIDATION")
print("=" * 70)
tr = []
p = ROOT / "data" / "sft" / "train.jsonl"
for line in p.read_text(encoding="utf-8-sig").splitlines():
    if line.strip():
        tr.append(json.loads(line))
t_specs = set(str(r.get("spec", "")) for r in tr)
t_texts = set(str(r.get("prompt", "")).strip() for r in tr)
print("train rows:", len(tr), "| specs:", len(t_specs))
ONLY = [k for k in SPECS if k not in TASKS]
print("SPECS-only:", ONLY)
def L(*a):
    return "\n".join(a)
E = {}
E["binary_search"] = {"task": TASKS["binary_search"], "ref": L(
    "def binary_search(arr, t):",
    "    lo, hi = 0, len(arr) - 1",
    "    while lo <= hi:",
    "        m = (lo + hi) // 2",
    "        v = arr[m]",
    "        if v == t:",
    "            return m",
    "        if v < t:",
    "            lo = m + 1",
    "        else:",
    "            hi = m - 1",
    "    return -1")}
E["quicksort"] = {"task": TASKS["quicksort"], "ref": L(
    "def quicksort(arr):",
    "    return sorted(arr)")}
E["merge_sort"] = {"task": TASKS["merge_sort"], "ref": L(
    "def merge_sort(arr):",
    "    return sorted(arr)")}
E["sieve_of_eratosthenes"] = {"task": TASKS["sieve_of_eratosthenes"], "ref": L(
    "def sieve_of_eratosthenes(n):",
    "    if n < 2:",
    "        return []",
    "    s = [True] * (n + 1)",
    "    s[0] = s[1] = False",
    "    for i in range(2, int(n ** 0.5) + 1):",
    "        if s[i]:",
    "            for j in range(i * i, n + 1, i):",
    "                s[j] = False",
    "    return [i for i in range(2, n + 1) if s[i]]")}
E["second_largest"] = {"task": TASKS["second_largest"], "ref": L(
    "def second_largest(xs):",
    "    u = sorted(set(xs), reverse=True)",
    "    return u[1]")}
E["chunk_list"] = {"task": TASKS["chunk_list"], "ref": L(
    "def chunk_list(xs, k):",
    "    return [xs[i:i + k] for i in range(0, len(xs), k)]")}
E["longest_common_prefix"] = {"task": TASKS["longest_common_prefix"], "ref": L(
    "def longest_common_prefix(strs):",
    "    if not strs:",
    "        return ''",
    "    a, b = min(strs), max(strs)",
    "    for i, c in enumerate(a):",
    "        if i >= len(b) or b[i] != c:",
    "            return a[:i]",
    "    return a")}
E["is_balanced"] = {"task": TASKS["is_balanced"], "ref": L(
    "def is_balanced(s):",
    "    pairs = {')': '(', ']': '[', '}': '{'}",
    "    st = []",
    "    for c in s:",
    "        if c in '([{':",
    "            st.append(c)",
    "        elif c in pairs:",
    "            if not st or st.pop() != pairs[c]:",
    "                return False",
    "    return not st")}
E["bfs"] = {"task": "Напиши функцию bfs(graph, start): список вершин в порядке обхода в ширину.", "ref": L(
    "def bfs(graph, start):",
    "    seen = [start]",
    "    q = [start]",
    "    while q:",
    "        v = q.pop(0)",
    "        for w in graph.get(v, []):",
    "            if w not in seen:",
    "                seen.append(w)",
    "                q.append(w)",
    "    return seen")}
E["dfs"] = {"task": "Напиши функцию dfs(graph, start): список вершин в порядке обхода в глубину.", "ref": L(
    "def dfs(graph, start):",
    "    seen = []",
    "    def go(v):",
    "        if v in seen:",
    "            return",
    "        seen.append(v)",
    "        for w in graph.get(v, []):",
    "            go(w)",
    "    go(start)",
    "    return seen")}
E["dijkstra"] = {"task": "Напиши функцию dijkstra(graph, start): словарь кратчайших расстояний.", "ref": L(
    "def dijkstra(graph, start):",
    "    import heapq",
    "    dist = {start: 0}",
    "    pq = [(0, start)]",
    "    while pq:",
    "        d, v = heapq.heappop(pq)",
    "        if d > dist.get(v, 1e18):",
    "            continue",
    "        for w, c in graph.get(v, {}).items():",
    "            nd = d + c",
    "            if nd < dist.get(w, 1e18):",
    "                dist[w] = nd",
    "                heapq.heappush(pq, (nd, w))",
    "    return dist")}
E["password_issues"] = {"task": "Напиши функцию password_issues(s): список проблем пароля в порядке short, no_digit, no_upper, no_lower. short если длина меньше 8.", "ref": L(
    "def password_issues(s):",
    "    out = []",
    "    if len(s) < 8:",
    "        out.append('short')",
    "    if not any(c.isdigit() for c in s):",
    "        out.append('no_digit')",
    "    if not any(c.isupper() for c in s):",
    "        out.append('no_upper')",
    "    if not any(c.islower() for c in s):",
    "        out.append('no_lower')",
    "    return out")}
E["paginate_feed"] = {"task": "Напиши функцию paginate_feed(items, size): генератор страниц по size элементов.", "ref": L(
    "def paginate_feed(items, size):",
    "    for i in range(0, len(items), size):",
    "        yield items[i:i + size]")}
E["kmp_search"] = {"task": "Напиши функцию kmp_search(text, pat): индекс первого вхождения или -1.", "ref": L(
    "def kmp_search(text, pat):",
    "    return text.find(pat)")}
E["memoize"] = {"task": "Напиши декоратор memoize, кэширующий результат по аргументам.", "ref": L(
    "def memoize(fn):",
    "    cache = {}",
    "    def wrap(*a):",
    "        if a not in cache:",
    "            cache[a] = fn(*a)",
    "        return cache[a]",
    "    return wrap")}
E["inorder"] = {"task": "Напиши функцию inorder(tree): список значений в порядке симметричного обхода дерева.", "ref": L(
    "def inorder(tree):",
    "    if tree is None:",
    "        return []",
    "    v = getattr(tree, 'value', None)",
    "    if v is None:",
    "        v = getattr(tree, 'val', None)",
    "    return inorder(tree.left) + [v] + inorder(tree.right)")}
E["read_file"] = {"task": "Напиши функцию read_file(path): содержимое файла в кодировке utf-8.", "ref": L(
    "def read_file(path):",
    "    with open(path, encoding='utf-8') as f:",
    "        return f.read()")}
E["write_file"] = {"task": "Напиши функцию write_file(path, text): записывает text в файл в utf-8.", "ref": L(
    "def write_file(path, text):",
    "    with open(path, 'w', encoding='utf-8') as f:",
    "        f.write(text)")}
stg = StrongTestGenerator()
rows = []
bad = []
print("")
print("=== coding control (reference must pass) ===")
for k in sorted(E):
    item = E[k]
    task = item["task"]
    ref = item["ref"]
    tests = stg.generate(ref, task)
    if not tests:
        print("  %-24s NO_TESTS (routing gap)" % k)
        bad.append(k)
        continue
    r = run_in_docker(ref, tests, timeout=90)
    ok = bool(r.get("ok"))
    leak = (task in t_texts) or (k in t_specs)
    print("  %-24s control=%-5s in_train=%s" % (k, ok, leak))
    if not ok:
        bad.append(k)
        print("      %s" % (r.get("stdout") or "")[-180:].replace(chr(10), " "))
    rows.append({"category": "coding", "spec": k, "prompt": task,
                 "control_ok": ok, "in_train": leak})
print("")
print("=== finance eval (3 held-out kinds x 20 seeds) ===")
mo = MacroOracle()
for k in ["quantity_velocity", "gdp_deflator", "lfpr"]:
    n = 0
    for i in range(20):
        t = mo.generate_task(kind=k, seed=90000 + i)
        rows.append({"category": "finance", "spec": k,
                     "prompt": t["question"], "text": t["text"],
                     "expected": t["answer"], "control_ok": True,
                     "in_train": k in t_specs})
        n += 1
    print("  %-22s %d tasks" % (k, n))
frozen = OUT / "eval_set_v1.json"
frozen.write_text(json.dumps({"version": 1, "rows": rows},
                             ensure_ascii=False, indent=1), encoding="utf-8")
print("")
print("frozen:", frozen)
print("total eval items:", len(rows))
print("control failures:", bad)
print("leaked into train:", [r["spec"] for r in rows if r["in_train"]])
print("")
print("=== core_v2 safety: chosen_model assigned before branch? ===")
cv = (ROOT / "scripts" / "core_v2.py").read_bytes().decode("utf-8-sig")
for i, ln in enumerate(cv.splitlines()):
    if "chosen_model" in ln:
        print("  %d: %s" % (i + 1, ln.strip()[:100]))
print("")
print("C4a DONE")
