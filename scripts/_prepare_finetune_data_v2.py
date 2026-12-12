# G:\Romul\scripts\_prepare_finetune_data_v2.py
import sys, os
_ROOT = r"G:\Romul"
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from scripts.adapter_trainer import AdapterTrainer

def main():
    t = AdapterTrainer()
    for category in ["coding", "finance"]:
        data = t._collect_data(category, limit=200)
        if not data:
            print(f"[{category}] нет данных")
            continue
        out_path = os.path.join(_ROOT, "data", f"finetune_{category}.txt")
        with open(out_path, "w", encoding="utf-8") as f:
            for text in data:
                if text and len(text) > 50:
                    f.write(text + "\n\n")
        print(f"[{category}] {len(data)} текстов → {out_path} ({os.path.getsize(out_path)} bytes)")

if __name__ == "__main__":
    main()