@'
# _create_docs.py — V3.28.3: docs (architecture.md, containers.md, README.md)
from pathlib import Path

DOCS = Path("docs")
DOCS.mkdir(parents=True, exist_ok=True)

arch = """# Romul - архитектура

> Эволюционирующий модульный ИИ на Python. Версия ядра v3.18 (student).

## Философия

- Ядро НЕ обучается. Только адаптеры и блоки.
- Знание - блок. Компетенция - контейнер.
- Base Model + LoRA Adapters.
- Один чат, автоматическое переключение через Router.
- Romul не выдумывает. Если не знает - «не знаю».

## ЯДРО (Core)

- `Core` - реестр контейнеров, блоков, связей.
- `core/identity.json` - версия, stage, capabilities, containers_registered.
- `core/core_map.json` - карта связей блоков.
- `core/links.json` - связи (131).
- `Core.stats()` -> version, containers, blocks, links, capabilities.

Итого: 12 зарегистрированных контейнеров, 65 блоков, 131 связь, 221 capability.

## КОНТЕЙНЕРЫ (17 папок в containers/)

| Контейнер | Назначение |
|---|---|
| core | Ядро, реестр блоков |
| perception | Восприятие (вход) |
| reasoning | Рассуждения, вывод |
| language | RAG, BPE, LSTM, LLM |
| memory | 4 типа памяти (working/episodic/semantic/procedural) |
| consolidation | 4 фазы консолидации |
| interface | CLI, Gradio |
| meta | SelfEval, SelfReflection, Goals, Health |
| vector_store | ChromaDB, embeddings |
| router | Keyword + embedding роутинг |
| finance | MarketData, TA, News, Forecast, Advisor, Events, Macro |
| coding | CodeReader, Generator, Debugger, Refactorer, ProjectBuilder, AdapterTrainer |
| general | Общие знания |
| law | Юридические знания |
| medicine | Медицинские знания |
| psychology | Психология |
| science | Наука |

## БЛОКИ

- 65 блоков (по identity.json).
- Каждый блок - знание/компетенция.
- `Block` - класс, `Container` - группа блоков.

## СВЯЗИ

- 131 связь (по identity.json).
- `Link` - связь между блоками.
- `LinksManager` - управление связями.
- `Salience` - важность блока.
- Hebbian learning: связи усиливаются при использовании.

## CAPABILITIES (221)

- ML/NN: classification, CNN, LSTM, backprop, PyTorch.
- NLP: BPE, embeddings, LM, generation, LLM.
- RAG: hybrid search (BM25 + cosine), confidence 2.0, SelfReflection 2.0.
- Finance: MOEX API, ЦБ РФ, TA (RSI/MACD/Bollinger/ATR), News Sentiment, XGBoost forecast, Financial Advisor, Events, Macro VAR.
- Coding: AST reader, code generator, debugger, refactorer, project builder, LoRA.
- KG: entity/relation extraction, path finding.
- Meta: Goals, Health, Creative Discovery, Temporal Knowledge.

## Поток обработки

[Вход] -> Router -> RAG/Adapter -> Block -> [Ответ]
         |
       Core (реестр)
         |
       Links (связи) -> Salience -> Consolidation

## Версии

- v0.0-v1.0 - архитектура (блоки 0-14).
- v1.1-v2.0 - бонусы B1-B9 (ChromaDB, GUI, LLM, Scheduler).
- v2.0-v2.9 - финансы и кодинг.
- v3.0-v3.18 - student (auto-training, temporal, self-learning, quantum).
- v3.19-v3.28 - гибридный RAG, confidence 2.0, SelfReflection 2.0, KG 2.0, Goals, Creative Discovery, Temporal 2.0, регрессия, мониторинг, docs.

## Ссылки

- `docs/containers.md` - детали по контейнерам.
- `README.md` - обзор и установка.
"""

cont = """# Контейнеры Romul

> 17 папок в `containers/`, 12 зарегистрированы в `core/identity.json`.

| Контейнер | Блоков | Описание |
|---|---|---|
| core | 5 | Ядро: Core, identity, core_map, links |
| perception | 2 | Восприятие входа |
| reasoning | 3 | Рассуждения, вывод |
| language | 6 | RAG, BPE, LSTM, LLM, embedder |
| memory | 8 | 4 типа памяти + importance + promotion |
| consolidation | 4 | 4 фазы (день/вечер/ночь/утро) |
| interface | 4 | CLI-чат, Gradio, Scheduler |
| meta | 12 | SelfEval, SelfReflection, Goals, Health, ScientificDiscovery, TemporalKnowledge, KnowledgeGraph |
| vector_store | 2 | ChromaDB + Embedder (кэш) |
| router | 2 | Keyword + embedding роутинг |
| finance | 12 | MarketData, TA, News, Forecast, Advisor, Events, Macro |
| coding | 10 | CodeReader, Generator, Debugger, Refactorer, ProjectBuilder, AdapterTrainer, AutoLearning |
| general | - | Общие знания |
| law | - | Юридические знания |
| medicine | - | Медицинские знания |
| psychology | - | Психология |
| science | - | Наука |

## Зарегистрированные (12)

core, perception, reasoning, language, memory, consolidation, interface, meta, vector_store, router, finance, coding

## Итого

- 17 папок в containers/
- 12 зарегистрированных
- 65 блоков
- 131 связь
- 221 capability
"""

readme = """# Romul

> Эволюционирующий модульный ИИ на Python. Версия ядра v3.18 (student).

## Что это

Romul - модульный ИИ, вдохновлённый мозгом:
- ЯДРО (Core) - реестр контейнеров, блоков, связей.
- КОНТЕЙНЕРЫ (17) - группы блоков (finance, coding, language, memory, meta, ...).
- БЛОКИ (65) - знания и компетенции.
- СВЯЗИ (131) - связи между блоками (Hebbian learning).
- CAPABILITIES (221) - возможности.

## Возможности

- RAG с гибридным поиском (BM25 + cosine), confidence 2.0.
- Knowledge Graph - 1141 узел, 14819 рёбер.
- SelfReflection 2.0 - 4 критерия (relevance, completeness, accuracy, style).
- Goal-Setting - цели + ежедневная сверка.
- Creative Discovery - каузальные гипотезы (граф + шаблоны).
- Temporal Knowledge 2.0 - граф событий + времени.
- Finance - MOEX, ЦБ РФ, TA (RSI/MACD/Bollinger/ATR), News, XGBoost forecast, Financial Advisor.
- Coding - AST reader, code generator, debugger, refactorer, project builder, LoRA.
- Quantum - Qiskit, PennyLane, VQC, QCNN.

## Установка

```powershell
# 1. Активировать venv
.\\romul-env\\Scripts\\Activate.ps1

# 2. Установить зависимости (если ещё нет)
pip install -r requirements.txt

# 3. Запустить чат
python scripts\\chat.py