import _tee
import json
from pathlib import Path

rq = Path(r"G:\Romul\data\request_queue.jsonl")
if rq.exists():
    items = [json.loads(line) for line in rq.read_text(encoding="utf-8").splitlines() if line.strip()]
    print(f"RequestQueue: {len(items)} записей")
    for item in items[-5:]:
        print(f"  {item.get('timestamp', '?')[:19]} | {item.get('category', '?')} | {item.get('query', '')[:100]}")
else:
    print("request_queue.jsonl не найден")
