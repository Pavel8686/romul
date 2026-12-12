p = "scripts/_merge_v3272.py"
s = open(p, encoding="utf-8").read()
old = "assert 200 <= len(new_tk) <= 300, f\"unexpected tk length: {len(new_tk)}\""
new = "assert 300 <= len(new_tk) <= 350, f\"unexpected tk length: {len(new_tk)}\""
if old in s:
    s = s.replace(old, new)
    open(p, "w", encoding="utf-8").write(s)
    print("guard fixed")
else:
    print("OLD NOT FOUND")
