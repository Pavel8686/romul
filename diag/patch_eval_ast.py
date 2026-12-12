from pathlib import Path
import shutil
p = Path(r"G:\Romul\scripts\eval_student.py")
txt = p.read_text(encoding="utf-8-sig")
if "def _ast_code(" in txt:
    print("already patched")
    raise SystemExit(0)
lines = txt.splitlines()
if "import ast" not in lines:
    for i, l in enumerate(lines):
        if l == "import argparse":
            lines.insert(i + 1, "import ast")
            break
start = None
end = None
for i, l in enumerate(lines):
    if l == "def _compile_trim(src):":
        start = i
    if l.startswith("CYR = "):
        end = i
        break
if start is None or end is None:
    print("ABORT: markers not found", start, end)
    raise SystemExit(2)
NEW = [
 "def _parse_trim(src):",
 "    lines = src.splitlines()",
 "    try:",
 "        return ast.parse(src), src",
 "    except SyntaxError:",
 "        pass",
 "    for i in range(len(lines), 0, -1):",
 "        cand = \"\\n\".join(lines[:i])",
 "        try:",
 "            return ast.parse(cand), cand",
 "        except SyntaxError:",
 "            continue",
 "    return None, src",
 "",
 "",
 "def _ast_code(src):",
 "    tree, cand = _parse_trim(src)",
 "    if tree is None:",
 "        return src",
 "    lines = cand.splitlines()",
 "    keep = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,",
 "            ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign,",
 "            ast.AugAssign)",
 "    segs = []",
 "    for node in tree.body:",
 "        if isinstance(node, keep):",
 "            start = node.lineno",
 "            dec = getattr(node, \"decorator_list\", [])",
 "            if dec:",
 "                start = min(d.lineno for d in dec)",
 "            end = node.end_lineno or start",
 "            segs.append(\"\\n\".join(lines[start - 1:end]))",
 "    if segs:",
 "        return \"\\n\\n\".join(segs)",
 "    return cand",
 "",
 "",
 "def extract_code(text):",
 "    if not text:",
 "        return \"\"",
 "    fences = re.findall(r\"```(?:python|py)?\\s*(.*?)```\", text, re.S)",
 "    if fences:",
 "        code = \"\\n\\n\".join(f.strip() for f in fences)",
 "        return _ast_code(code)",
 "    m = re.search(r\"(?m)^(def |class |import |from )\", text)",
 "    if m:",
 "        return _ast_code(text[m.start():].strip())",
 "    return _ast_code(text.strip())",
 "",
 "",
]
lines[start:end] = NEW
out = "\n".join(lines) + "\n"
compile(out, str(p), "exec")
p.write_text(out, encoding="utf-8")
print("patched:", p)
for d in [Path(r"G:\Romul\deploy_h100"), Path(r"G:\Romul\deploy_32b")]:
    if d.exists():
        shutil.copy2(p, d / "eval_student.py")
        print("copied to:", d)
print("OK")
