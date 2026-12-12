p = "scripts/_merge_v3272.py"
s = open(p, encoding="utf-8").read()
old = '''stats_start = None
for i in range(tl_start + 1, len(tk_lines)):
    if l.startswith("    def stats(self):") if (l := tk_lines[i]) else False:
        stats_start = i
        break
if stats_start is None:
    for i in range(tl_start + 1, len(tk_lines)):
        if tk_lines[i].startswith("    def stats(self):"):
            stats_start = i
            break
'''
new = '''stats_start = None
for i in range(tl_start + 1, len(tk_lines)):
    if tk_lines[i].startswith("    def stats(self):"):
        stats_start = i
        break
'''
if old in s:
    s = s.replace(old, new)
    open(p, "w", encoding="utf-8").write(s)
    print("fixed")
else:
    print("OLD NOT FOUND")
