===============================================================
ROMUL H100 DEPLOY PACKAGE  (v6 dataset)
===============================================================

ПРИ РЕЗЕРВАЦИИ:
- H100 80GB, Linux, CUDA 12.x, >=16 vCPU, >=128GB RAM, >=240GB disk
- почасовая тарификация без минимума, диск сохраняется при остановке

ВСЕ КОМАНДЫ ВЫПОЛНЯЮТСЯ ИЗ КОРНЯ ПАКЕТА:  cd deploy_h100

1. ПРОВЕРКА ОКРУЖЕНИЯ (2 мин, до скачивания весов)
   python verify_env.py
   Ждём: "sm_90" в arch list, VRAM ~80, bf16 True, bnb >= 0.43

2. УСТАНОВИТЬ ЗАВИСИМОСТИ
   pip install -r requirements.txt
   (включает pytest - нужен для экзамена)

3. СКАЧАТЬ ВЕСА НА ИНСТАНСЕ (не везти из дома)
   huggingface-cli download Qwen/Qwen2.5-Coder-7B-Instruct \
     --local-dir models/Qwen2.5-Coder-7B-Instruct \
     --exclude "*.gguf" "*.bin"

4. SMOKE TEST (10 шагов на 7B)
   python sft_train_v2.py \
     --root . --data train_v6.jsonl --eval_data eval_v6.jsonl \
     --model models/Qwen2.5-Coder-7B-Instruct \
     --epochs 2 --batch_size 4 --limit_train 24 --limit_eval 12 \
     --qlora --out adapters/smoke_test
   Ждём: TRAIN: PASS, base untouched: True

5. SWEEP (4 конфигурации, ~40 мин)
   python sft_train_v2.py --root . --data train_v6.jsonl --eval_data eval_v6.jsonl \
     --model models/Qwen2.5-Coder-7B-Instruct \
     --rank 4 --lr 1e-4 --epochs 8 --patience 2 --qlora --batch_size 6 \
     --out adapters/sweep_r4_lr1e-4
   python sft_train_v2.py --root . --data train_v6.jsonl --eval_data eval_v6.jsonl \
     --model models/Qwen2.5-Coder-7B-Instruct \
     --rank 4 --lr 3e-4 --epochs 8 --patience 2 --qlora --batch_size 6 \
     --out adapters/sweep_r4_lr3e-4
   python sft_train_v2.py --root . --data train_v6.jsonl --eval_data eval_v6.jsonl \
     --model models/Qwen2.5-Coder-7B-Instruct \
     --rank 8 --lr 1e-4 --epochs 8 --patience 2 --qlora --batch_size 6 \
     --out adapters/sweep_r8_lr1e-4
   python sft_train_v2.py --root . --data train_v6.jsonl --eval_data eval_v6.jsonl \
     --model models/Qwen2.5-Coder-7B-Instruct \
     --rank 2 --lr 3e-4 --epochs 10 --patience 2 --qlora --batch_size 6 \
     --out adapters/sweep_r2_lr3e-4

6. ВЫБРАТЬ ЛУЧШУЮ ПО eval_loss
   grep -r "best_eval_loss" adapters/sweep_*/train_report.json

7. ЭКЗАМЕН ЛУЧШЕЙ МОДЕЛИ (~10 мин)
   python eval_student.py \
     --base models/Qwen2.5-Coder-7B-Instruct \
     --adapter adapters/sweep_ЛУЧШАЯ/best \
     --eval_set eval_set_v1.json \
     --out results/student_eval.json
   Примечание: по умолчанию локальный раннер тестов (без Docker).
   Для строгой изоляции добавь --runner docker, если образ доступен.

8. СРАВНИТЬ С УЧИТЕЛЕМ
   Учитель:  coding 18/18 CI95 [82.4%, 100%]
             finance 49/60 CI95 [70.1%, 89.4%]
   Ученик:   results/student_eval.json

9. ЗАБРАТЬ РЕЗУЛЬТАТЫ И ПОГАСИТЬ
   Скачать:  adapters/sweep_*/best/, train_report.json, results/student_eval.json
   Погасить инстанс.

===============================================================
