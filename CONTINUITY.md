# Continuity Ledger

Last updated: 2026-01-16 01:10 (MSK)

## Цель (Goal)

Создать систему аналитики телеком-данных с архитектурой: **Excel → DuckDB → SQL Queries → Excel Reports**

## Ограничения/Предположения (Constraints/Assumptions)

- Проект для телеком-аналитики (Economic Security)
- Приоритет: надёжность > скорость
- Параноидальное отношение к потере данных
- Всё общение и документация на русском языке
- Код на Python 3.10+ с обязательными Type Hints
- **SQL-first подход**: вся аналитика через DuckDB SQL запросы

## Ключевые решения (Key Decisions)

- **2026-01-16**: Структура проекта — `analysis_v2/` (core, reports, config, utils) + `tests/` + `queries/`
- **2026-01-16**: Tech Stack — **DuckDB** (SQL аналитика), Polars (загрузка), Pandas (Excel отчёты), loguru
- **2026-01-16**: Архитектура — Excel → Parquet Cache → DuckDB → SQL Views → Pandas → Excel Reports
- **2026-01-16**: Git — ветка `main`, remote на GitHub (AllexandrKnife/PandasAI_Project_v4_SQL)
- **2026-01-16**: Маржа — хранить ТОЛЬКО в процентах (10.0 = 10%), НЕ в долях
- **2026-01-16**: Работа с Git/файлами — ТОЛЬКО через MCP API, НЕ через `run_command`

## Состояние (State)

Фаза: **SQL Analytics Ready**. DuckDB интеграция завершена, SQL запросы работают, готовы к созданию Excel отчётов.

## Выполнено (Done)

**Git & Структура:**
- Создана структура: `analysis_v2/`, `tests/`, `queries/`
- Настроен Git, GitHub remote, выполнены push (3 коммита)
- Актуализированы `.agent/` настройки

**DuckDB Integration (коммит 572a2c8):**
- Создан `analysis_v2/core/database.py` — DuckDBManager для работы с БД
- Создан `analysis_v2/core/io.py` — загрузка Excel → Polars с предобработкой
- Создан `analysis_v2/config/business_rules.py` — константы, пороги, правила
- Добавлен DuckDB в `requirements.txt`
- Протестировано: 550 строк, 276 фантомных каналов (убыток 6.27 млрд руб)

**SQL Analytics (коммит 019f9bf):**
- Создан `queries/analytics_queries.sql` — 7 категорий SQL запросов (20+ VIEW)
- Создан `analysis_v2/core/queries.py` — Python API для SQL запросов
- Протестировано: все запросы работают, выявлено 224 убыточных контракта

## Сейчас (Now)

Готовы к созданию главного ETL-пайплайна и Excel генератора отчётов.

## Далее (Next)

**Следующая задача (по плану):**
1. ~~Вариант C → Закоммитить прогресс~~ ✅ Выполнено
2. ~~Вариант A → SQL-запросы для отчётов~~ ✅ Выполнено
3. **Вариант D → Главный ETL-пайплайн** (`main_pipeline.py`)
4. **Вариант B → Excel-генератор** (`excel_reporter.py`)

**Конкретные шаги:**
- Создать `main_pipeline.py` с функцией `run_full_analysis(input_xlsx, output_dir)`
- Создать `analysis_v2/reports/excel_reporter.py` для генерации Excel отчётов
- Написать unit-тесты для критичных модулей

## Открытые вопросы (Open Questions)

- Формат Excel отчёта: сколько листов, какие колонки на каждом?
- Нужна ли ML-модель для аномалий (IsolationForest) или достаточно SQL?
- Автоматизация: cron/scheduler для регулярных запусков?

## Рабочий набор (Working Set)

**Файлы:**
- `analysis_v2/core/database.py` — DuckDB менеджер
- `analysis_v2/core/io.py` — загрузка данных
- `analysis_v2/core/queries.py` — SQL запросы
- `queries/analytics_queries.sql` — SQL VIEW
- `CONTINUITY.md`

**Команды:**
- `python test_duckdb.py` — тест DuckDB
- `python test_queries.py` — тест SQL запросов
- `mcp_git_git_add`, `mcp_git_git_commit` — Git через MCP

**MCP серверы:**
- `mcp_git` — для Git операций
- `mcp_filesystem` — для файловых операций
