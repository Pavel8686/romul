"""
llm_generate.py
B8.Б — Генерация через предобученную LLM (rugpt3small).
Контейнер language. Версия Romul v1.8.Б.

Использует ai-forever/rugpt3small_based_on_gpt2 (125M параметров).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import torch
from transformers import pipeline


# Singleton
_generator = None


def get_generator():
    """Загружает модель один раз (при первом вызове)."""
    global _generator
    if _generator is None:
        print("Загрузка rugpt3small (125M параметров)...")
        _generator = pipeline(
            "text-generation",
            model="ai-forever/rugpt3small_based_on_gpt2",
            device=-1,  # CPU
        )
        print("Модель загружена.")
    return _generator


def generate(prompt, max_length=100, temperature=0.8, top_k=50, top_p=0.95,
             repetition_penalty=1.2, num_return_sequences=1):
    """
    Генерирует текст через rugpt3small.

    prompt: стартовая фраза.
    max_length: максимальная длина (в токенах).
    temperature: креативность (0.7-0.9 — оптимально).
    top_k: сколько топ-токенов рассматривать.
    top_p: ядерное сэмплирование.
    repetition_penalty: штраф за повторы.
    """
    gen = get_generator()

    result = gen(
        prompt,
        max_new_tokens=max_length,
        temperature=temperature,
        top_k=top_k,
        top_p=top_p,
        repetition_penalty=repetition_penalty,
        num_return_sequences=num_return_sequences,
        do_sample=True,
        pad_token_id=gen.tokenizer.eos_token_id,
    )

    if num_return_sequences == 1:
        return result[0]["generated_text"]
    return [r["generated_text"] for r in result]


if __name__ == "__main__":
    print("=" * 60)
    print("Тест LLM-генерации (rugpt3small)")
    print("=" * 60)
    print()

    prompts = [
        "Жил старик со своею старухой",
        "Что такое RSI?",
        "Python — это",
        "Курс рубля зависит от",
    ]

    for p in prompts:
        print(f"Старт: {p!r}")
        print("-" * 60)
        text = generate(p, max_length=120, temperature=0.8)
        print(text)
        print()

    print("=" * 60)
    print("LLM-генератор работает.")
    print("=" * 60)