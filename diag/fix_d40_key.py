"""Fix d40: item['text'] -> item['instruction']."""
from pathlib import Path
p = Path(r"G:\Romul\diag\d40_baseline_hardbench.py")
t = p.read_bytes().decode("utf-8-sig")
n = t.count("item['text']")
t = t.replace("item['text']", "item.get('instruction') or item.get('text', '')")
compile(t, str(p), "exec")
p.write_text(t, encoding="utf-8")
print("replaced:", n)
