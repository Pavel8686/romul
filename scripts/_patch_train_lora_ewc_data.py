# G:\Romul\scripts\_patch_train_lora_ewc_data.py
"""train_lora_ewc: принимает --data-file (JSONL) из AdapterTrainer."""
import os, sys
_ROOT = r"G:\Romul"
path = os.path.join(_ROOT, "scripts", "train_lora_ewc.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bak = path + ".bak.v4212d"
if not os.path.exists(bak):
    with open(bak, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"backup: {bak}")

# 1. Добавить аргумент --data-file
OLD_ARG = '    parser.add_argument("--dry-run", action="store_true")'
NEW_ARG = ('    parser.add_argument("--dry-run", action="store_true")\n'
           '    parser.add_argument("--data-file", default=None, '
           'help="JSONL с текстами (из AdapterTrainer)")')
if OLD_ARG in text:
    text = text.replace(OLD_ARG, NEW_ARG, 1)
    print("  FIX1: --data-file")
else:
    print("  WARN1: --dry-run не найден")

# 2. Заменить блок "Данные из ReplayBuffer" на data-file или ReplayBuffer
OLD_DATA = '''    # 3. Данные из ReplayBuffer
    from scripts.replay_buffer import ReplayBuffer
    rb = ReplayBuffer()
    samples = rb.sample(category=args.category, n=100) if hasattr(rb, "sample") else []
    if not samples:
        print(f"[LoRA+EWC] нет данных для {args.category} в replay_buffer")
        return
    print(f"[LoRA+EWC] samples: {len(samples)}")'''

NEW_DATA = '''    # 3. Данные из data-file (AdapterTrainer) или ReplayBuffer
    samples = []
    if args.data_file:
        import json
        print(f"[LoRA+EWC] data-file: {args.data_file}")
        with open(args.data_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        item = json.loads(line)
                        if isinstance(item, str):
                            samples.append({"answer": item})
                        elif isinstance(item, dict):
                            samples.append(item)
                    except Exception as e:
                        print(f"  skip: {e}")
        print(f"[LoRA+EWC] samples from file: {len(samples)}")
    else:
        from scripts.replay_buffer import ReplayBuffer
        rb = ReplayBuffer()
        samples = rb.sample(category=args.category, n=100) if hasattr(rb, "sample") else []
        print(f"[LoRA+EWC] samples from replay: {len(samples)}")
    if not samples:
        print(f"[LoRA+EWC] нет данных для {args.category}")
        return'''

if OLD_DATA in text:
    text = text.replace(OLD_DATA, NEW_DATA, 1)
    print("  FIX2: --data-file или ReplayBuffer")
else:
    print("  WARN2: блок ReplayBuffer не найден")

# 3. Извлечение texts — поддержать оба формата
OLD_TEXTS = '    texts = [s.get("answer", s.get("prompt", "")) for s in samples if isinstance(s, dict)]'
NEW_TEXTS = '''    texts = []
    for s in samples:
        if isinstance(s, dict):
            t = s.get("answer") or s.get("text") or s.get("prompt") or ""
        else:
            t = str(s)
        if t:
            texts.append(t)
    print(f"[LoRA+EWC] texts: {len(texts)}")'''
if OLD_TEXTS in text:
    text = text.replace(OLD_TEXTS, NEW_TEXTS, 1)
    print("  FIX3: texts из answer/text/prompt")
else:
    print("  WARN3: texts блок не найден")

# 4. Проверить, что texts не пусто
OLD_CHECK = '''    if not texts:
        print("[LoRA+EWC] пустые samples (не dict)")
        return'''
if OLD_CHECK in text:
    text = text.replace(OLD_CHECK, "    if not texts:\n        print(\"[LoRA+EWC] пустые texts\")\n        return", 1)
    print("  FIX4: texts check")

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("OK: train_lora_ewc принимает --data-file")