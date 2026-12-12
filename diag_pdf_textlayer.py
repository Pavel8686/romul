from pathlib import Path
from pypdf import PdfReader

root = Path(r"G:\Romul\data\inbox\books\finance")
files = sorted(root.rglob("*.pdf"))
print("PDF TOTAL:", len(files))
text_n = scan_n = err_n = 0
checked = files[:60]
for p in checked:
    try:
        r = PdfReader(str(p))
        pages = len(r.pages)
        chars = 0
        for i in range(min(3, pages)):
            chars += len(r.pages[i].extract_text() or "")
        kind = "TEXT" if chars >= 300 else "SCAN"
        if kind == "TEXT":
            text_n += 1
        else:
            scan_n += 1
        print("%-4s pages=%-4d chars=%-6d %s" % (kind, pages, chars, p.name[:70]))
    except Exception as e:
        err_n += 1
        print("ERR  %s | %s" % (p.name[:60], type(e).__name__))
print("SUMMARY: text=%d scan=%d err=%d checked=%d" % (text_n, scan_n, err_n, len(checked)))
