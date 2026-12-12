# _create_readme.py
from pathlib import Path

readme = """# Romul

> Эволюционирующий модульный ИИ на Python. Версия ядра **v3.18 (student)**.

## Что это

Romul — модульный ИИ, вдохновлённый мозгом:
- **ЯДРО** (Core) — реестр контейнеров, блоков, связей.
- **КОНТЕЙНЕРЫ** (17) — группы блоков (finance, coding, language, memory, meta, ...).
- **БЛОКИ** (65) — знания и компетенции.
- **СВЯЗИ** (131) — связи между блоками (Hebbian learning).
- **CAPABILITIES** (221) — возможности.

## Возможности

- **RAG** с гибридным поиском (BM25 + cosine), confidence 2.0.
- **Knowledge Graph** — 1141 узел, 14819 рёбер.
- **SelfReflection 2.0** — 4 критерия (relevance, completeness, accuracy, style).
- **Goal-Setting** — цели + ежедневная сверка.
- **Creative Discovery** — каузальные гипотезы (граф + шаблоны).
- **Temporal Knowledge 2.0** — граф событий + времени.
- **Finance** — MOEX, ЦБ РФ, TA (RSI/MACD/Bollinger/ATR), News, XGBoost forecast, Financial Advisor.
- **Coding** — AST reader, code generator, debugger, refactorer, project builder, LoRA.
- **Quantum** — Qiskit, PennyLane, VQC, QCNN.

## Установка

Активировать venv: `.\\romul-env\\Scripts\\Activate.ps1`

Установить зависимости: `pip install -r requirements.txt`

Запустить чат: `python scripts\\chat.py`

## Использование

`python scripts\\chat.py`

Команды:
- `/ask <вопрос>` — RAG-ответ.
- `/discover <тема>` — Scientific Discovery (regular + creative).
- `/temporal events <start> <end>` — timeline событий.
- `/temporal causal <topic>` — creative гипотезы + события.
- `/goals` — список целей.
- `/reflect <вопрос>` — SelfReflection 2.0 (4 критерия).
- `/rag` — статус гибридного поиска.
- `/bm25-rebuild` — сброс кэша BM25.
- `/help` — все команды.

## Тесты

`python tests\\regression_v3.28.py`

Ожидание: `PASSED: 36, FAILED: 0`.

## Архитектура

См. `docs/architecture.md` и `docs/containers.md`.

## Версии

- v0.0–v1.0 — архитектура (блоки 0–14).
- v1.1–v2.0 — бонусы (ChromaDB, GUI, LLM, Scheduler).
- v2.0–v2.9 — финансы и кодинг.
- v3.0–v3.18 — student.
- v3.19–v3.28 — гибридный RAG, confidence 2.0, KG 2.0, Goals, Creative Discovery, Temporal 2.0, регрессия, мониторинг, docs.
"""

Path("README.md").write_text(readme, encoding="utf-8")
print(f"README.md: {len(readme)} bytes")
print("OK")
