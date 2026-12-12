try:
    import _tee
except Exception:
    pass
import sys
import re
from pathlib import Path
ROOT = Path(r"G:\Romul")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

print("=" * 70)
print("CPU-2 REQUEST QUEUE AUDIT")
print("=" * 70)

files_to_check = [
    ROOT / "scripts" / "evolution_engine.py",
    ROOT / "scripts" / "core_v2.py",
]

for fpath in files_to_check:
    if not fpath.exists():
        continue
    
    print(f"\n=== Checking: {fpath.name} ===")
    lines = fpath.read_text(encoding="utf-8-sig").splitlines()
    
    # Ищем упоминания queue, request, добавление и извлечение
    queue_lines = []
    for i, ln in enumerate(lines):
        lower_ln = ln.lower()
        if "queue" in lower_ln or "request" in lower_ln:
            # Берем контекст: сама строка + 2 строки до и после
            start = max(0, i - 2)
            end = min(len(lines), i + 3)
            queue_lines.append((i + 1, lines[start:end]))
    
    if not queue_lines:
        print("  No queue/request references found.")
        continue
        
    # Группируем по типам операций
    adds = [ln for ln_num, block in queue_lines for ln in block if "add" in ln.lower() or "append" in ln.lower() or "put" in ln.lower()]
    clears = [ln for ln_num, block in queue_lines for ln in block if "clear" in ln.lower() or "pop" in ln.lower() or "get" in ln.lower() or "empty" in ln.lower() or "drain" in ln.lower()]
    
    print(f"  Total lines mentioning queue/request: {len(queue_lines)}")
    print(f"  Operations that ADD to queue: {len(adds)}")
    print(f"  Operations that REMOVE/CLEAR queue: {len(clears)}")
    
    if len(adds) > 0 and len(clears) == 0:
        print("  ⚠️ WARNING: Queue items are added, but no clear/pop/get found in this file!")
    elif len(clears) > 0:
        print("  ✅ Queue appears to have a removal mechanism.")
        
    # Покажем ключевые фрагменты
    print("\n  Key snippets:")
    shown = 0
    for ln_num, block in queue_lines:
        text = " ".join(block).strip()
        if ("append" in text.lower() or "put" in text.lower() or 
            "clear" in text.lower() or "pop" in text.lower() or 
            "process" in text.lower() or "drain" in text.lower()):
            print(f"    Line {ln_num}: {text[:120]}")
            shown += 1
            if shown >= 6:
                print("    ... (truncated)")
                break

print("\n" + "=" * 70)
print("CPU-2 AUDIT DONE")
print("=" * 70)
