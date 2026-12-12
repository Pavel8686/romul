from pathlib import Path
p = Path("apply_v3.31_macro_chat.py")
data = p.read_bytes()
if data.startswith(b"\xef\xbb\xbf"):
    p.write_bytes(data[3:])
    print("BOM removed")
else:
    print("No BOM")
