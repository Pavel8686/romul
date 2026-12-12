"""
romul_v0_2.py
Блок 2 — Классическое ML. Контейнер reasoning. Версия Romul v0.2.

Задача: обучить 3 модели на ирисах, сравнить, выбрать лучшую.
Это бейзлайн Romul — точка отсчёта для будущих версий.
"""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)
import matplotlib.pyplot as plt
import os
import json

os.makedirs("logs/day", exist_ok=True)

# === ШАГ 1. Загружаем подготовленные данные ===
print("=" * 60)
print("ШАГ 1. Загрузка data/iris_v1.npz")
print("=" * 60)

data = np.load("data/iris_v1.npz")
X_train, y_train = data["X_train"], data["y_train"]
X_val,   y_val   = data["X_val"],   data["y_val"]
X_test,  y_test  = data["X_test"],  data["y_test"]

print(f"Train:      {X_train.shape}")
print(f"Validation: {X_val.shape}")
print(f"Test:       {X_test.shape}")
print()

# === ШАГ 2. Определяем модели ===
print("=" * 60)
print("ШАГ 2. Три модели")
print("=" * 60)

models = {
    "LogisticRegression": LogisticRegression(max_iter=200, random_state=42),
    "DecisionTree":       DecisionTreeClassifier(max_depth=5, random_state=42),
    "KNN_k5":             KNeighborsClassifier(n_neighbors=5),
}

# === ШАГ 3. Обучаем и оцениваем ===
print("=" * 60)
print("ШАГ 3. Обучение и оценка")
print("=" * 60)

results = {}

for name, model in models.items():
    print(f"\n--- {name} ---")

    # Обучение
    model.fit(X_train, y_train)

    # Предсказания
    y_train_pred = model.predict(X_train)
    y_val_pred   = model.predict(X_val)
    y_test_pred  = model.predict(X_test)

    # Метрики
    metrics = {
        "train_acc": accuracy_score(y_train, y_train_pred),
        "val_acc":   accuracy_score(y_val,   y_val_pred),
        "test_acc":  accuracy_score(y_test,  y_test_pred),
        "val_f1":    f1_score(y_val, y_val_pred, average="macro"),
        "val_prec":  precision_score(y_val, y_val_pred, average="macro"),
        "val_rec":   recall_score(y_val, y_val_pred, average="macro"),
    }
    results[name] = metrics

    print(f"  Train accuracy: {metrics['train_acc']:.4f}")
    print(f"  Val   accuracy: {metrics['val_acc']:.4f}")
    print(f"  Test  accuracy: {metrics['test_acc']:.4f}")
    print(f"  Val   F1:       {metrics['val_f1']:.4f}")
    print(f"  Val   precision:{metrics['val_prec']:.4f}")
    print(f"  Val   recall:   {metrics['val_rec']:.4f}")

print()

# === ШАГ 4. Демонстрация переобучения ===
print("=" * 60)
print("ШАГ 4. Переобучение (дерево без ограничения глубины)")
print("=" * 60)

overfit_tree = DecisionTreeClassifier(random_state=42)  # без max_depth
overfit_tree.fit(X_train, y_train)

train_acc = accuracy_score(y_train, overfit_tree.predict(X_train))
val_acc   = accuracy_score(y_val,   overfit_tree.predict(X_val))

print(f"Train accuracy: {train_acc:.4f}")
print(f"Val   accuracy: {val_acc:.4f}")
print(f"Разница:        {train_acc - val_acc:.4f}")
if train_acc - val_acc > 0.05:
    print("→ Признак переобучения: train сильно выше val.")
else:
    print("→ Переобучения нет.")
print()

# === ШАГ 5. Выбираем лучшую модель ===
print("=" * 60)
print("ШАГ 5. Лучшая модель по val_accuracy")
print("=" * 60)

best_name = max(results, key=lambda n: results[n]["val_acc"])
best_metrics = results[best_name]
print(f"Победитель: {best_name}")
print(f"  val_acc = {best_metrics['val_acc']:.4f}")
print(f"  val_f1  = {best_metrics['val_f1']:.4f}")
print()

# === ШАГ 6. Confusion matrix и отчёт лучшей модели ===
print("=" * 60)
print("ШАГ 6. Confusion matrix лучшей модели")
print("=" * 60)

best_model = models[best_name]
y_test_pred = best_model.predict(X_test)
cm = confusion_matrix(y_test, y_test_pred)
print("Confusion matrix (test):")
print(cm)
print()
print("Classification report:")
print(classification_report(
    y_test, y_test_pred,
    target_names=["setosa", "versicolor", "virginica"]
))

# === ШАГ 7. График сравнения моделей ===
fig, ax = plt.subplots(figsize=(10, 6))
names = list(results.keys())
x = np.arange(len(names))
width = 0.25

ax.bar(x - width, [results[n]["train_acc"] for n in names], width, label="Train")
ax.bar(x,          [results[n]["val_acc"]   for n in names], width, label="Val")
ax.bar(x + width, [results[n]["test_acc"]  for n in names], width, label="Test")

ax.set_ylabel("Accuracy")
ax.set_title("Сравнение моделей Romul v0.2")
ax.set_xticks(x)
ax.set_xticklabels(names, rotation=15)
ax.legend()
ax.set_ylim(0.7, 1.05)
ax.grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig("logs/day/romul_v0_2_models.png", dpi=100)
plt.close()  # не открывать окно, только сохранить
print("График: logs/day/romul_v0_2_models.png")

# === ШАГ 8. Сохраняем результат ===
print()
print("=" * 60)
print("ШАГ 8. Сохранение результатов")
print("=" * 60)

report = {
    "version": "v0.2",
    "best_model": best_name,
    "metrics": {k: {m: float(v) for m, v in vals.items()} for k, vals in results.items()},
}
with open("logs/day/romul_v0_2_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("Отчёт: logs/day/romul_v0_2_report.json")

print()
print("=" * 60)
print("Romul v0.2 — принимает решения.")
print("=" * 60)