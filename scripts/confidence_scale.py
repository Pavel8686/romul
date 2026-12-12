"""
confidence_scale.py
V3.10.11 — Шкала уверенности. Контейнер interface.
"""


def to_scale(confidence):
    """
    Конвертирует confidence (0.0–1.0) в шкалу 1–10 с цветом.

    Возвращает:
    - score: 1–10
    - color: 🟢 / 🟡 / 🟠 / 🔴
    - label: высокая / средняя / низкая / очень низкая
    """
    if confidence is None:
        return {"score": 0, "color": "⚫", "label": "нет данных"}

    # 1–10
    score = max(1, min(10, int(confidence * 10 + 0.5)))

    # Цвет по шкале
    if score >= 8:
        color = "🟢"
        label = "высокая"
    elif score >= 6:
        color = "🟡"
        label = "средняя"
    elif score >= 4:
        color = "🟠"
        label = "низкая"
    else:
        color = "🔴"
        label = "очень низкая"

    return {
        "score": score,
        "color": color,
        "label": label,
        "raw": round(confidence, 3),
    }


def format_scale(confidence):
    """Форматирует для вывода в чат."""
    s = to_scale(confidence)
    if s["score"] == 0:
        return f"Уверенность: {s['color']} {s['label']}"
    return f"Уверенность: {s['score']}/10 {s['color']} ({s['label']})"


if __name__ == "__main__":
    print("=" * 60)
    print("Тест шкалы уверенности")
    print("=" * 60)

    tests = [0.95, 0.85, 0.75, 0.65, 0.55, 0.45, 0.35, 0.25, 0.1, 0.0, None]

    for c in tests:
        print(f"  {str(c):>5} → {format_scale(c)}")