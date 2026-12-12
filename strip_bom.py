from pathlib import Path
p = Path("scripts/macro_forecast.py")
data = p.read_bytes()
if data.startswith(b"\xef\xbb\xbf"):
    p.write_bytes(data[3:])
    print("BOM removed")
else:
    print("No BOM")
