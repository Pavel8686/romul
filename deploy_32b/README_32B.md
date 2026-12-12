ROMUL 32B DEPLOY — RTX 4090 24GB
QLoRA + gradient checkpointing + micro-batch 1 + grad_accum 4
Все команды из корня пакета: cd deploy_32b

Данные:
  train_v6.jsonl        1316 train rows, 110858 supervised tokens
  eval_v6_clean.jsonl   200 eval rows, без точных promptов экзамена
  eval_set_v1.json      финальный экзамен, 78 задач

1) ENV
   python verify_env.py
   Ждём: ENV CHECK: PASS, VRAM ~24, bf16 True

2) DEPENDENCIES
   pip install -r requirements.txt

3) WEIGHTS
   huggingface-cli download Qwen/Qwen2.5-Coder-32B-Instruct \
     --local-dir models/Qwen2.5-Coder-32B-Instruct \
     --exclude "*.gguf" "*.bin"

4) HARNESS SELFTEST
   python eval_student.py --selftest --runner local
   Ждём: EVAL SELFTEST: PASS

5) TRAIN SELFTEST
   python sft_train_v3.py --root . --data train_v6.jsonl \
     --eval_data eval_v6_clean.jsonl \
     --model models/Qwen2.5-Coder-32B-Instruct --selftest
   Ждём: SELFTEST: PASS

6) SMOKE + SPEED
   export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
   export COMMON="--root . --data train_v6.jsonl --eval_data eval_v6_clean.jsonl --model models/Qwen2.5-Coder-32B-Instruct --qlora --batch_size 1 --grad_accum 4 --max_len 384"
   python sft_train_v3.py $COMMON --rank 2 --epochs 1 --limit_train 24 --limit_eval 12 --out adapters/smoke32
   Ждём: TRAIN: PASS. Смотрим sup_tokens_per_sec в adapters/smoke32/train_report.json.

7) SWEEP
   A:
   python sft_train_v3.py $COMMON --rank 2 --lr 1e-4 --epochs 3 --patience 2 --out adapters/sweep32_r2_lr1e-4
   B:
   python sft_train_v3.py $COMMON --rank 2 --lr 2e-4 --epochs 3 --patience 2 --out adapters/sweep32_r2_lr2e-4
   C:
   python sft_train_v3.py $COMMON --rank 4 --lr 1e-4 --epochs 3 --patience 2 --out adapters/sweep32_r4_lr1e-4
   D optional:
   python sft_train_v3.py $COMMON --rank 2 --lr 3e-4 --epochs 3 --patience 2 --out adapters/sweep32_r2_lr3e-4

8) SELECT BEST
   grep -H '"best_eval_loss"' adapters/sweep32_*/train_report.json
   Выбрать минимальный best_eval_loss. Не train_loss.

9) EXAM BEST
   python eval_student.py --base models/Qwen2.5-Coder-32B-Instruct \
     --adapter adapters/sweep32_ЛУЧШАЯ/best \
     --eval_set eval_set_v1.json --out results/student32_eval.json \
     --load_4bit --runner local --max_new 384

10) OPTIONAL BASELINE SAME HARNESS
   python eval_student.py --base models/Qwen2.5-Coder-32B-Instruct \
     --adapter none --eval_set eval_set_v1.json \
     --out results/base32_eval.json --load_4bit --runner local --max_new 384

Сравнение:
   учитель/база 32B: coding 18/18, finance 49/60
   ученик: results/student32_eval.json

OOM fallback:
   --max_len 320
   --grad_accum 8
   --rank 2 только
   export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

Забрать:
   adapters/sweep32_*/best/
   adapters/sweep32_*/train_report.json
   results/*.json
Погасить инстанс.
