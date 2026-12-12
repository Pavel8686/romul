# check_romul.py

# 1. Проверяем NumPy
import numpy as np
print(f"NumPy версия: {np.__version__}")
# Создадим простой массив, имитируя входные данные
data = np.array([1, 2, 3])
print(f"NumPy работает! Массив: {data}")

# 2. Проверяем Matplotlib
import matplotlib
print(f"Matplotlib версия: {matplotlib.__version__}")
# Не будем открывать окно, просто проверим импорт
print("Matplotlib готов к построению графиков!")

# 3. Проверяем Scikit-learn
import sklearn
print(f"Scikit-learn версия: {sklearn.__version__}")

# 4. Проверяем PyTorch — самое важное для нейросети
import torch
print(f"PyTorch версия: {torch.__version__}")

# Проверим, видит ли PyTorch видеокарту (если она есть)
if torch.cuda.is_available():
    print(f"GPU доступен: {torch.cuda.get_device_name(0)}")
else:
    print("GPU не найден, будем обучать Romul на CPU (это нормально для старта).")

# Создадим простейший "тензор" (основной тип данных в PyTorch)
x = torch.tensor([1.0, 2.0, 3.0])
print(f"PyTorch работает! Тензор: {x}")