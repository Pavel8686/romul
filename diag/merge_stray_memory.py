"""Слить stray-память в G:\Romul\data + нормализовать схему replay."""
import json
import shutil
from pathlib import Path

ROOT = Path(r"G:\Romul")
MAIN = ROOT / "data"
SKIP = ("romul-env", "site-packages", "__pycache__", ".git", "models")
MAIN.mkdir(parents=True, exist_ok=True)


def load_jsonl(p):
    out = []
    if p.exists():
        for line in p.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out


def norm(x):
    """Привести старую запись к схеме task/answer/code/category."""
    if "task" not in x and "prompt" in x:
        x["task"] = x.pop("prompt")
    x.setdefault("task", "")
    x.setdefault("answer", "")
    x.setdefault("code", "")
    x.setdefault("category", "general")
    if "verified" not in x:
        x["legacy"] = True
    return x


def key(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


for nm in ["replay_buffer.jsonl", "request_queue.jsonl",
           "episodic_memory.jsonl"]:
    main_p = MAIN / nm
    items = load_jsonl(main_p)
    if nm == "replay_buffer.jsonl":
        items = [norm(x) for x in items]
    seen = {key(x) for x in items}
    added = 0
    strays = []
    for p in ROOT.rglob(nm):
        if any(s in p.parts for s in SKIP):
            continue
        if p.resolve() == main_p.resolve():
            continue
        strays.append(p)
        for x in load_jsonl(p):
            if nm == "replay_buffer.jsonl":
                x = norm(x)
            k = key(x)
            if k not in seen:
                seen.add(k)
                items.append(x)
                added += 1
    if main_p.exists():
        shutil.copy(main_p, main_p.with_suffix(main_p.suffix + ".bak.merge"))
    with main_p.open("w", encoding="utf-8") as f:
        for x in items:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    for p in strays:
        p.rename(p.with_suffix(p.suffix + ".merged"))
    print("%-24s total=%d added=%d strays=%d"
          % (nm, len(items), added, len(strays)))

kt = MAIN / "knowledge_tree"
kt.mkdir(parents=True, exist_ok=True)
for cat in ["coding", "finance"]:
    fn = cat + ".json"
    main_p = kt / fn
    tree = {"nodes": {}, "verified": [], "failed": []}
    if main_p.exists():
        tree = json.loads(main_p.read_text(encoding="utf-8-sig"))
    before = len(tree.get("nodes", {}))
    strays = []
    for p in ROOT.rglob(fn):
        if any(s in p.parts for s in SKIP):
            continue
        if p.resolve() == main_p.resolve():
            continue
        if p.parent.name != "knowledge_tree":
            continue
        strays.append(p)
        t = json.loads(p.read_text(encoding="utf-8-sig"))
        tree.setdefault("nodes", {}).update(t.get("nodes", {}))
        for b in ["verified", "failed"]:
            for i in t.get(b, []):
                if i not in tree.setdefault(b, []):
                    tree[b].append(i)
    tree["verified"] = [i for i in tree.get("verified", []) if i in tree["nodes"]]
    tree["failed"] = [i for i in tree.get("failed", [])
                      if i in tree["nodes"] and i not in tree["verified"]]
    if main_p.exists():
        shutil.copy(main_p, main_p.with_suffix(".json.bak.merge"))
    main_p.write_text(json.dumps(tree, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    for p in strays:
        p.rename(p.with_suffix(".json.merged"))
    print("%-24s nodes %d -> %d verified=%d failed=%d strays=%d"
          % (fn, before, len(tree["nodes"]), len(tree["verified"]),
             len(tree["failed"]), len(strays)))

print("\nMERGE DONE")
