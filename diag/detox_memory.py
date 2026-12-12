"""Очистка памяти Romul: оставляем только проверенные, качественные записи."""
import json
from pathlib import Path
import shutil

ROOT = Path(r"G:\Romul")
replay_path = ROOT / "data" / "a_replay_buffer.jsonl"  # Исправленный путь, если был изменён
if not replay_path.exists():
    replay_path = ROOT / "data" / "replay_buffer.jsonl"

tree_path = ROOT / "data" / "knowledge_tree" / "coding.json"

print("=== Начало детоксикации памяти ===")

# 1. Бэкап
if replay_path.exists():
    shutil.copy(replay_path, replay_path.with_suffix(".jsonl.bak.detox"))
    print(f"[OK] Бэкап replay_buffer создан")

if tree_path.exists():
    shutil.copy(tree_path, tree_path.with_suffix(".json.bak.detox"))
    print(f"[OK]Bэкап knowledge_tree создан")

# 2. Очистка replay_buffer
clean_replay = []
if replay_path.exists():
    with open(replay_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                # Проверяем наличие кода или ответа
                has_code = bool(item.get("code") or item.get("answer"))
                # Проверяем fitness, если есть (из evolution)
                fitness = item.get("meta", {}).get("fitness", 1.0)
                
                # Оставляем только записи с кодом и высоким fitness
                if has_code and fitness >= 0.8:
                    clean_replay.append(item)
            except json.JSONDecodeError:
                continue

    with open(replay_path, "w", encoding="utf-8") as f:
        for item in clean_replay:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"[OK] replay_buffer: {len(clean_replay)} качественных записей")

# 3. Очистка knowledge_tree (coding)
if tree_path.exists():
    with open(tree_path, "r", encoding="utf-8") as f:
        tree = json.load(f)
    
    clean_nodes = {}
    clean_verified = []
    
    for node_id, node in tree.get("nodes", {}).items():
        # Оставляем только verified с fitness >= 0.8
        if node.get("status") == "verified" and node.get("fitness", 0.0) >= 0.8:
            clean_nodes[node_id] = node
            clean_verified.append(node_id)
            
    tree["nodes"] = clean_nodes
    tree["verified"] = clean_verified
    # failed оставляем как есть, они нужны для retry_failed
    
    with open(tree_path, "w", encoding="utf-8") as f:
        json.dump(tree, f, ensure_ascii=False, indent=2)
        
    print(f"[OK] knowledge_tree/coding.json: {len(clean_verified)} verified узлов (высокое качество)")

print("\n=== Детокс завершён ===")
print("Теперь Romul будет учиться только на чистых, проверенных данных.")
