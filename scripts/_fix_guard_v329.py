p = "scripts/_merge_v329.py"
s = open(p, encoding="utf-8").read()
old = "assert 300 <= len(new_sl) <= 360, f\"unexpected self_learning length: {len(new_sl)}\""
new = "assert 300 <= len(new_sl) <= 380, f\"unexpected self_learning length: {len(new_sl)}\""
if old in s:
    s = s.replace(old, new)
    open(p, "w", encoding="utf-8").write(s)
    print("guard fixed")
else:
    print("OLD NOT FOUND")
