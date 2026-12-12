"""
data_loader.py
Блок 1 — Данные. Контейнер perception. Версия Romul v0.1.

Задача: загрузить датасет ирисов, посмотреть его, разделить на
train/val/test и нормализовать.
"""

import numpy as np
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt
import os

# Создаём папку для графиков, если её нет
os.makedirs("logs/day", exist_ok=True)

# === ШАГ 1. Загружаем датасет ===
print("=" * 60)
print("ШАГ 1. Загрузка датасета ирисов")
print("=" * 60)

iris = load_iris()
X = iris.data        # признаки (150 x 4)
y = iris.target      # метки (150,)

print(f"Размер X (признаки): {X.shape}")
print(f"Размер y (метки):    {y.shape}")
print(f"Классы:              {iris.target_names.tolist()}")
print(f"Признаки:            {iris.feature_names}")
print(f"Первые 5 примеров X:\n{X[:5]}")
print(f"Первые 5 меток y:    {y[:5]}")
print()

# === ШАГ 2. Разведочный анализ (EDA) ===
print("=" * 60)
print("ШАГ 2. Разведочный анализ")
print("=" * 60)

print(f"Min по признакам:    {X.min(axis=0)}")
print(f"Max по признакам:    {X.max(axis=0)}")
print(f"Среднее по признакам:{X.mean(axis=0).round(2)}")
print(f"Стд по признакам:    {X.std(axis=0).round(2)}")
print()

# Сколько примеров каждого класса
unique, counts = np.unique(y, return_counts=True)
for cls, cnt in zip(unique, counts):
    print(f"Класс {iris.target_names[cls]}: {cnt} примеров")
print()

# === ШАГ 3. Разделение на train/val/test ===
print("=" * 60)
print("ШАГ 3. Разделение данных")
print("=" * 60)

# Сначала отделяем test (15%)
X_temp, X_test, y_temp, y_test = train_test_split(
    X, y, test_size=0.15, random_state=42, stratify=y
)

# Потом из оставшегося отделяем validation (15% от исходного ~ 17.6% от temp)
X_train, X_val, y_train, y_val = train_test_split(
    X_temp, y_temp, test_size=0.176, random_state=42, stratify=y_temp
)

print(f"Train:      X={X_train.shape}, y={y_train.shape}")
print(f"Validation: X={X_val.shape},   y={y_val.shape}")
print(f"Test:       X={X_test.shape},  y={y_test.shape}")
print()

# === ШАГ 4. Нормализация ===
print("=" * 60)
print("ШАГ 4. Нормализация (StandardScaler)")
print("=" * 60)

scaler = StandardScaler()

# ВАЖНО: fit только на train, transform на всех
X_train_scaled = scaler.fit_transform(X_train)
X_val_scaled   = scaler.transform(X_val)
X_test_scaled  = scaler.transform(X_test)

print("ДО нормализации (train):")
print(f"  min: {X_train.min(axis=0)}")
print(f"  max: {X_train.max(axis=0)}")
print()
print("ПОСЛЕ нормализации (train):")
print(f"  min: {X_train_scaled.min(axis=0).round(2)}")
print(f"  max: {X_train_scaled.max(axis=0).round(2)}")
print(f"  mean:{X_train_scaled.mean(axis=0).round(2)}")
print(f"  std: {X_train_scaled.std(axis=0).round(2)}")
print()

# === ШАГ 5. Сохраняем подготовленные данные ===
print("=" * 60)
print("ШАГ 5. Сохранение данных в data/")
print("=" * 60)

np.savez(
    "data/iris_v1.npz",
    X_train=X_train_scaled,
    y_train=y_train,
    X_val=X_val_scaled,
    y_val=y_val,
    X_test=X_test_scaled,
    y_test=y_test,
)
print("Сохранено: data/iris_v1.npz")
print()

# === ШАГ 6. Графики EDA ===
print("=" * 60)
print("ШАГ 6. Построение графиков")
print("=" * 60)

# График 1: распределение двух признаков по классам
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

# Левый: длина и ширина чашелистика
for cls in range(3):
    mask = y == cls
    axes[0].scatter(
        X[mask, 0], X[mask, 1],
        label=iris.target_names[cls], alpha=0.7
    )
axes[0].set_xlabel("Длина чашелистика (см)")
axes[0].set_ylabel("Ширина чашелистика (см)")
axes[0].set_title("Признаки 0 и 1")
axes[0].legend()

# Правый: длина и ширина лепестка
for cls in range(3):
    mask = y == cls
    axes[1].scatter(
        X[mask, 2], X[mask, 3],
        label=iris.target_names[cls], alpha=0.7
    )
axes[1].set_xlabel("Длина лепестка (см)")
axes[1].set_ylabel("Ширина лепестка (см)")
axes[1].set_title("Признаки 2 и 3")
axes[1].legend()

plt.tight_layout()
plt.savefig("logs/day/iris_eda_v1.png", dpi=100)
plt.show()
print("График сохранён: logs/day/iris_eda_v1.png")

print()
print("=" * 60)
print("Romul v0.1 — данные загружены, изучены, подготовлены.")
print("=" * 60)