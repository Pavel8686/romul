"""
self_reflection.py
v3.6 — SelfReflection. Контейнер meta. Версия Romul v3.6.

Анализ своих ответов: уверенность, полнота, согласованность.
"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vector_store import VectorStore
from unknown_memory import UnknownMemory


class SelfReflection:
    """Саморефлексия Romul."""

    def __init__(self, root=None):
        if root is None:
            root = Path(__file__).resolve().parent.parent
        self.root = Path(root)
        self.vstore = VectorStore(self.root)
        self.unknown = UnknownMemory(self.root)
        self.log_path = self.root / "containers" / "meta" / "reflections.json"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.reflections = self._load_reflections()

    def _load_reflections(self):
        if self.log_path.exists():
            with open(self.log_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"reflections": []}

    def _save_reflections(self):
        with open(self.log_path, "w", encoding="utf-8") as f:
            json.dump(self.reflections, f, ensure_ascii=False, indent=2)

    # =========================================================
    # Анализ ответа
    # =========================================================

    def reflect(self, question, answer, confidence=None, sources=None):
        """Анализирует ответ Romul."""
        reflection = {
            "question": question,
            "answer": answer[:500],
            "timestamp": datetime.now().isoformat(),
            "confidence": confidence,
            "sources": sources or [],
        }

        reflection["confidence_score"] = self._score_confidence(confidence)
        # V3.25.2: 4 критерия
        reflection["relevance"] = self._assess_relevance(question, answer, sources)
        reflection["completeness"] = self._assess_completeness(question, answer)
        reflection["accuracy"] = self._assess_accuracy(question, answer, confidence, sources)
        reflection["style"] = self._assess_style(answer)
        reflection["consistency"] = self._check_consistency(answer)  # оставить для обратной совместимости
        reflection["quality_score"] = self._compute_quality(reflection)

        # 5. Рекомендации
        reflection["improvements"] = self._suggest_improvements(reflection)

        # Сохраняем
        self.reflections["reflections"].append(reflection)
        self._save_reflections()

        return reflection

    def _assess_relevance(self, question, answer, sources):
        """V3.25.2b: релевантность — совпадение слов (без пунктуации) + источники."""
        import re
        stop = {"что", "как", "где", "когда", "почему", "это", "в", "на", "и", "или", "не", "такое"}
        q_words = {w for w in re.findall(r'\w+', question.lower()) if w not in stop and len(w) > 2}
        a_words = {w for w in re.findall(r'\w+', answer.lower()) if w not in stop and len(w) > 2}
        if q_words:
            overlap = len(q_words & a_words) / len(q_words)
        else:
            overlap = 0.5
        word_score = min(1.0, overlap * 1.5)
        source_bonus = 1.0 if sources else 0.5
        relevance = round(word_score * 0.6 + source_bonus * 0.4, 3)
        return {
            "word_overlap": round(overlap, 3),
            "word_score": round(word_score, 3),
            "source_bonus": source_bonus,
            "overall": relevance,
        }

    def _assess_accuracy(self, question, answer, confidence, sources):
        """V3.25.2: точность — confidence + отсутствие маркеров неуверенности."""
        # 1. Confidence (если есть)
        conf_score = confidence if confidence is not None else 0.5
        # 2. Маркеры неуверенности
        uncertain_markers = ["не знаю", "возможно", "наверное", "кажется", "не уверен", "может быть"]
        answer_lower = answer.lower()
        uncertain_count = sum(1 for m in uncertain_markers if m in answer_lower)
        certainty_bonus = max(0.0, 1.0 - uncertain_count * 0.3)  # -0.3 за каждый маркер
        # 3. Наличие источников
        source_bonus = 0.1 if sources else 0.0
        accuracy = round(min(1.0, conf_score * 0.7 + certainty_bonus * 0.2 + source_bonus), 3)
        return {
            "confidence": conf_score,
            "uncertain_markers": uncertain_count,
            "certainty_bonus": round(certainty_bonus, 3),
            "overall": accuracy,
        }

    def _assess_style(self, answer):
        """V3.25.2: стиль — длина предложений, мусор, капитализация."""
        import re
        # 1. Длина предложений (10–25 слов — хорошо)
        sentences = re.split(r'[.!?]+', answer)
        sentences = [s.strip() for s in sentences if s.strip()]
        if sentences:
            avg_words = sum(len(s.split()) for s in sentences) / len(sentences)
            if 10 <= avg_words <= 25:
                sentence_len_score = 1.0
            elif avg_words < 10:
                sentence_len_score = avg_words / 10
            else:
                sentence_len_score = max(0.5, 1.0 - (avg_words - 25) / 50)
        else:
            sentence_len_score = 0.0
        # 2. Мусор (спецсимволы, повторения)
        garbage_chars = sum(1 for c in answer if not c.isalnum() and c not in " .,!?-—:;()\n\t\"'")
        garbage_ratio = garbage_chars / max(1, len(answer))
        garbage_score = max(0.0, 1.0 - garbage_ratio * 5)
        # 3. Капитализация (первая буква предложения — заглавная)
        cap_score = 1.0 if sentences and all(s[0].isupper() for s in sentences if s) else 0.7
        style = round(sentence_len_score * 0.5 + garbage_score * 0.3 + cap_score * 0.2, 3)
        return {
            "avg_words": round(avg_words, 1) if sentences else 0,
            "sentence_len_score": round(sentence_len_score, 3),
            "garbage_score": round(garbage_score, 3),
            "cap_score": round(cap_score, 3),
            "overall": style,
        }



    # =========================================================
    # Оценки
    # =========================================================

    def _score_confidence(self, confidence):
        """Оценка уверенности (0-1)."""
        if confidence is None:
            return 0.5
        return round(confidence, 3)

    def _assess_completeness(self, question, answer):
        """V3.25.2b: полнота — длина + ключевые слова (без пунктуации) + детали."""
        import re
        # 1. Длина ответа
        length = len(answer)
        length_score = min(1.0, length / 200)
        # 2. Ключевые слова (без пунктуации)
        def clean_words(text):
            return set(re.findall(r'\w+', text.lower()))
        stop = {"что", "как", "где", "когда", "почему", "это", "в", "на", "и", "или", "не", "такое", "для"}
        q_words = clean_words(question) - stop
        a_words = clean_words(answer)
        if q_words:
            overlap = len(q_words & a_words) / len(q_words)
        else:
            overlap = 0.5
        keyword_score = min(1.0, overlap * 2)
        # 3. Детали (числа, проценты, даты)
        detail_score = 1.0 if re.search(r'\d+', answer) else 0.5
        # 4. Общая
        completeness = round((length_score * 0.3 + keyword_score * 0.5 + detail_score * 0.2), 3)
        return {
            "length": length,
            "length_score": round(length_score, 3),
            "keyword_overlap": round(overlap, 3),
            "keyword_score": round(keyword_score, 3),
            "detail_score": round(detail_score, 3),
            "overall": completeness,
        }

    def _check_consistency(self, answer):
        """Проверка на противоречия в ответе."""
        contradictions = []

        # Простая проверка на противоречия в одном ответе
        lower = answer.lower()

        if "растёт" in lower and "падает" in lower:
            contradictions.append("растёт и падает")
        if "повышается" in lower and "понижается" in lower:
            contradictions.append("повышается и понижается")
        if "увеличивается" in lower and "уменьшается" in lower:
            contradictions.append("увеличивается и уменьшается")

        return {
            "contradictions": contradictions,
            "score": 1.0 if not contradictions else 0.5,
        }

    def _compute_quality(self, reflection):
        """Общая оценка качества (4 критерия)."""
        rel = reflection.get("relevance", {}).get("overall", 0.5)
        comp = reflection.get("completeness", {}).get("overall", 0.5)
        acc = reflection.get("accuracy", {}).get("overall", 0.5)
        sty = reflection.get("style", {}).get("overall", 0.5)
        # V3.25.2: 4 критерия
        quality = round(rel * 0.30 + comp * 0.30 + acc * 0.25 + sty * 0.15, 3)
        return quality

    def _suggest_improvements(self, reflection):
        """Рекомендации по улучшению."""
        improvements = []

        if reflection["confidence_score"] < 0.5:
            improvements.append("Низкая уверенность — нужно больше данных")

        if reflection["completeness"]["overall"] < 0.5:
            improvements.append("Ответ неполный — расширить")

        if reflection["completeness"]["length"] < 50:
            improvements.append("Ответ короткий — нужно больше деталей")

        if reflection["consistency"]["contradictions"]:
            improvements.append(f"Противоречия: {reflection['consistency']['contradictions']}")

        if not improvements:
            improvements.append("Ответ хороший")

        return improvements

    # =========================================================
    # Обратная связь
    # =========================================================

    def learn_from_feedback(self, question, feedback, correction=None):
        """Учится на обратной связи."""
        entry = {
            "question": question,
            "feedback": feedback,
            "correction": correction,
            "timestamp": datetime.now().isoformat(),
        }

        if feedback == "bad":
            # Добавляем в unknown для повторного обучения
            self.unknown.add(
                content=f"Вопрос: {question}\nПравильный ответ: {correction or 'не указан'}",
                source="reflection_feedback",
            )
            entry["action"] = "added_to_unknown"

        self.reflections["reflections"].append(entry)
        self._save_reflections()

        return entry

    # =========================================================
    # Статистика
    # =========================================================

    def stats(self):
        """Статистика рефлексий."""
        reflections = self.reflections["reflections"]
        scores = [r["quality_score"] for r in reflections if "quality_score" in r]

        return {
            "total": len(reflections),
            "with_quality": len(scores),
            "avg_quality": round(sum(scores) / len(scores), 3) if scores else 0,
            "min_quality": min(scores) if scores else None,
            "max_quality": max(scores) if scores else None,
        }


if __name__ == "__main__":
    print("=" * 60)
    print("Тест SelfReflection")
    print("=" * 60)

    sr = SelfReflection()

    # Тест 1: Хороший ответ
    print("\n--- 1. Хороший ответ ---")
    r1 = sr.reflect(
        question="Что такое RSI?",
        answer="RSI — индекс относительной силы, показывает перекупленность или перепроданность актива. Значения выше 70 — перекупленность, ниже 30 — перепроданность.",
        confidence=0.85,
    )
    print(f"  Quality: {r1['quality_score']}")
    print(f"  Improvements: {r1['improvements']}")

    # Тест 2: Плохой ответ
    print("\n--- 2. Плохой ответ ---")
    r2 = sr.reflect(
        question="Что такое RSI?",
        answer="Ну это что-то про рынок",
        confidence=0.3,
    )
    print(f"  Quality: {r2['quality_score']}")
    print(f"  Improvements: {r2['improvements']}")

    # Тест 3: Противоречие
    print("\n--- 3. Противоречие ---")
    r3 = sr.reflect(
        question="Что с рублём?",
        answer="Рубль растёт и падает одновременно",
        confidence=0.5,
    )
    print(f"  Quality: {r3['quality_score']}")
    print(f"  Consistency: {r3['consistency']}")

    # Тест 4: Обратная связь
    print("\n--- 4. Обратная связь ---")
    fb = sr.learn_from_feedback(
        question="Что такое RSI?",
        feedback="bad",
        correction="RSI — индекс относительной силы, осциллятор",
    )
    print(f"  Feedback: {fb['feedback']}")
    print(f"  Action: {fb.get('action')}")

    # Статистика
    print("\n--- 5. Статистика ---")
    print(f"  {sr.stats()}")

    print()
    print("=" * 60)
    print("SelfReflection работает.")
    print("=" * 60)
