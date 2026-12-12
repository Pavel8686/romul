# Romul — архитектура

> Эволюционирующий модульный ИИ на Python. Версия ядра v3.18 (student).

## Философия

- Ядро НЕ обучается. Только адаптеры и блоки.
- Знание — блок. Компетенция — контейнер.
- Base Model + LoRA Adapters.
- Один чат, автоматическое переключение через Router.
- Romul не выдумывает. Если не знает — «не знаю».

## ЯДРО (Core)

- `Core` — реестр контейнеров, блоков, связей.
- `core/identity.json` — версия, stage, capabilities, containers_registered.
- `core/core_map.json` — карта связей блоков.
- `core/links.json` — связи (131).
- `Core.stats()` → version, containers, blocks, links, capabilities.

**Итого:** 12 зарегистрированных контейнеров, 65 блоков, 131 связь, 221 capability.

## КОНТЕЙНЕРЫ (17 папок в `containers/`)

| Контейнер | Назначение |
|---|---|
| `core` | Ядро, реестр блоков |
| `perception` | Восприятие (вход) |
| `reasoning` | Рассуждения, вывод |
| `language` | RAG, BPE, LSTM, LLM |
| `memory` | 4 типа памяти |
| `consolidation` | 4 фазы консолидации |
| `interface` | CLI, Gradio |
| `meta` | SelfEval, SelfReflection, Goals, Health |
| `vector_store` | ChromaDB, embeddings |
| `router` | Keyword + embedding роутинг |
| `finance` | MarketData, TA, News, Forecast, Advisor, Events, Macro |
| `coding` | CodeReader, Generator, Debugger, Refactorer, ProjectBuilder, AdapterTrainer |
| `general` | Общие знания |
| `law` | Юридические знания |
| `medicine` | Медицинские знания |
| `psychology` | Психология |
| `science` | Наука |

## БЛОКИ (65)

- 65 блоков (по `identity.json`).
- Каждый блок — знание/компетенция.
- `Block` — класс, `Container` — группа блоков.

## СВЯЗИ (131)

- `Link` — связь между блоками.
- `LinksManager` — управление связями.
- `Salience` — важность блока.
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

## Версии

- v0.0–v1.0 — архитектура (блоки 0–14).
- v1.1–v2.0 — бонусы B1–B9 (ChromaDB, GUI, LLM, Scheduler).
- v2.0–v2.9 — финансы и кодинг.
- v3.0–v3.18 — student (auto-training, temporal, self-learning, quantum).
- v3.19–v3.28 — гибридный RAG, confidence 2.0, SelfReflection 2.0, KG 2.0, Goals, Creative Discovery, Temporal 2.0, регрессия, мониторинг, docs.

## Ссылки

- `docs/containers.md` — детали по контейнерам.
- `README.md` — обзор и установка.
