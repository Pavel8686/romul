"""V4.10d: удалить DJVU из state['processed'] (чтобы find_new увидел).
Идемпотентно. Бэкап: data/inbox/watcher_state.json.bak.v410d
"""
import json
import shutil
from pathlib import Path

STATE = Path("data/inbox/watcher_state.json")
BAK = Path("data/inbox/watcher_state.json.bak.v410d")

if not STATE.exists():
    print(f"FAIL: {STATE} не найден")
    raise SystemExit(1)

if not BAK.exists():
    shutil.copy2(STATE, BAK)
    print(f"Бэкап: {BAK}")

s = json.loads(STATE.read_text(encoding="utf-8"))
djvu_before = [n for n in s.get("processed", []) if n.lower().endswith(".djvu")]
s["processed"] = [n for n in s.get("processed", []) if not n.lower().endswith(".djvu")]

STATE.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"OK: удалено {len(djvu_before)} DJVU из processed")
print(f"processed: {len(s['processed'])}")