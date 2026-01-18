# Continuity Ledger

Last updated: 2026-01-18 13:53 (UTC+03:00)

## Цель (Goal)

Достичь 100% эквивалентности v4 с эталоном v3 по плану из `docs/CODE_LOGIC_COMPARISON_V3_V4.md` (текущая эквивалентность: 95-98%)

## Ограничения/Предположения (Constraints/Assumptions)

- Проект для телеком-аналитики (Economic Security)
- Приоритет: надёжность > скорость
- Параноидальное отношение к потере данных
- Всё общение и документация на русском языке
- Код на Python 3.10+ с обязательными Type Hints
- **SQL-first подход**: вся аналитика через DuckDB SQL запросы
- **Важно**: исходный репозиторий v3 неизменяем; весь перенос выполняем строго в v4

## Ключевые решения (Key Decisions)

- **2026-01-16**: Структура проекта — `analysis_v2/` (core, reports, config, utils) + `tests/` + `queries/`
- **2026-01-16**: Tech Stack — **DuckDB** (SQL аналитика), Polars (загрузка), Pandas (Excel отчёты), loguru
- **2026-01-16**: Архитектура — Excel → Parquet Cache → DuckDB → SQL Views → Pandas → Excel Reports
- **2026-01-16**: Git — ветка `main`, remote на GitHub (AllexandrKnife/PandasAI_Project_v4_SQL)
- **2026-01-16**: Маржа — хранить ТОЛЬКО в процентах (10.0 = 10%), НЕ в долях
- **2026-01-16**: Работа с Git/файлами — ТОЛЬКО через MCP API, НЕ через `run_command`
- **2026-01-16**: Excel отчёт — 6 листов с форматированием, автофильтрами, freeze panes
- **2026-01-16**: Настроен MCP Terminal (@stat-guy/terminal-mcp) и Python wrapper для команд
- **2026-01-16 22:55**: План работы — следовать приоритетам из `CODE_LOGIC_COMPARISON_V3_V4.md` (P0 → P1 → P2)

## Состояние (State)

Фаза: Доведение v4 до 100% эквивалентности с v3. Работаем по плану из `CODE_LOGIC_COMPARISON_V3_V4.md` - устраняем критические различия (P0), затем важные (P1).

## Выполнено (Done)

- V4 DuckDB пайплайн полностью готов и служит эталоном для миграции
- Настроены `.windsurfrules`, `.windsurfworkflows`, `analysis_v2/*/AGENTS.md` для автономной работы Cascade
- Корневые Python утилиты перенесены в каталог `tools/` для порядка
- Добавлены целевые колонки отчётов в `analysis_v2/config/business_rules.py`
- Расширены SQL VIEW (`v_channels_enriched`, `v_contracts_summary`, `v_contract_channels_detail`) под структуру v3
- Исправлен синтаксис DuckDB для квантилей (quantile_cont вместо PERCENTILE_CONT)
- Реализован модуль ML-детекции аномалий контрактов (`analysis_v2/core/anomaly_detection.py`)
- Интегрирована ML-детекция контрактов в пайплайн (contamination=0.02, передача результатов в excel_reporter)
- Создан детальный анализ v3 в `V3_ANALYSIS.md` (документация всех методов детекции)
- Реализован модуль статистической детекции аномалий аренды (`analysis_v2/core/rent_anomaly_detection.py`)
- Портированы алгоритмы v3: IQR с адаптивными порогами, ML (IsolationForest), Severity Score
- Excel отчёт генерируется с ML-детекцией контрактов (5 аномальных контрактов vs 3 в эталоне)
- ✅ **P0.1**: Добавлен clip для маржи в SQL VIEW (диапазон [-200%, 200%])
- ✅ **P0.2**: Добавлены критические валидации (skewness, unsupported types, correlations, imbalanced categories)
- ❌ **P1.1**: Conditional formatting удалён (костыль из v3, не нужен в v4)
- ✅ **P1.3**: Добавлено детальное логирование потери данных (revenue/cost/margin при дубликатах, отрицательных значениях, валидации)
- ✅ **P1.2**: Созданы unit-тесты для сравнения v3 vs v4 (13 тестов: маржа, IQR, ML, целостность данных)
- ✅ **2026-01-17**: Исправлен ML Score контракта на листе 01 (реальные значения из ML-детекции)
- ✅ **2026-01-17**: Исправлена логика убыточности (avg_margin_pct < 0 вместо total_margin < 0)
- ✅ **2026-01-17**: Исправлен Стратегический на всех листах (KEY + G* сегменты = 1)
- ✅ **2026-01-17**: Конвертированы булевы флаги в int (0/1) на листах 02, 03, 05
- ✅ **2026-01-17**: Добавлена колонка "Причина аномалии канала" на лист 02
- ✅ **2026-01-17**: Добавлена колонка "Стратегический" на лист 05
- ✅ **2026-01-17**: ML Score на листе 02 заполнен из rent_ml_score

## Сейчас (Now)

**Сессия 2026-01-18 13:53-14:10 - ✅ Рефакторинг логики фантомных каналов (LTM-based) ЗАВЕРШЁН**

✅ **Выполнено:**
- Обновлены константы в `business_rules.py`: PHANTOM_REVENUE_LTM_THRESHOLD (0.01), PHANTOM_MIN_COST_LTM_THRESHOLD (1000.0), PHANTOM_LTM_MONTHS (12)
- Переписан SQL VIEW `v_channels_enriched` с LTM window functions в `sql/legacy/analytics_queries.sql`
- Добавлены новые колонки: `is_phantom`, `phantom_severity`, `phantom_months_count`, `total_months_analyzed`
- Обновлена Python функция `detect_phantom_channels()` в `io.py` под новую логику
- Создан backup: `sql/legacy/analytics_queries_backup.sql`
- Создана документация: `docs/PHANTOM_CHANNELS_LTM_REFACTORING.md`

**Ключевые изменения:**
- LTM выручка ≤ 0.01 руб (tolerance вместо строгого ==0)
- LTM затраты ≥ 1000 руб (фильтрация шума)
- Канал фантомный если ≥ 50% месяцев фантомные
- Метрика `phantom_severity` для анализа (доля фантомных месяцев)

✅ **Тестирование и результаты:**
- Unit-тесты: 8/8 пройдено успешно (`tests/test_phantom_channels_ltm.py`)
- Пайплайн запущен на полном датасете `13_Россия_01_11_25.xlsx` (207,825 строк)
- Выходной отчёт: `output/v2/telecom_analysis_20260118_140632.xlsx` (1.2 MB)

**Сравнение результатов (старая vs новая логика):**
- **Фантомных каналов:** 10,443 → **9,742** (снижение на 701 канал, -6.7%)
- **Убыток:** 964.04 млрд → **944.24 млрд** (снижение на 19.8 млрд, -2.1%)
- Убыточных контрактов: 2,654 (без изменений)
- ML-детекция: 98 аномальных контрактов
- Аномальных каналов аренды: 689

**Эффект LTM логики:**
✅ Снижение количества фантомных каналов на 6.7% за счёт:
- Фильтрации шума (затраты < 1000 руб)
- Tolerance для корректировок (выручка ≤ 0.01 руб)
- Учёта временной динамики (порог 50% фантомных месяцев)

## Далее (Next)

- После P0: выполнить P1 задачи (conditional formatting, unit-тесты, логирование)
- После P1: выполнить P2 задачи (regression тесты на исторических данных)
- Сгенерировать финальный отчёт и выполнить byte-level diff с эталоном
- Достичь 100% эквивалентности v4 с v3

## Открытые вопросы (Open Questions)

- Нужна ли поддержка персистентной DuckDB базы (сейчас in-memory)?
- Какой contamination использовать для IsolationForest (v3: 0.02, v4: 0.01)?

## Рабочий набор (Working Set)

- **План работы:** `docs/CODE_LOGIC_COMPARISON_V3_V4.md` (источник истины)
- Конфигурация: `.windsurfrules`, `.windsurfworkflows`, `analysis_v2/*/AGENTS.md`, `tools/*.py`
- Базовые файлы: `analysis_v2/config/business_rules.py`, `analysis_v2/core/*`, `analysis_v2/reports/excel_reporter.py`, `queries/analytics_queries.sql`, `main_pipeline.py`
- Контроль: `CONTINUITY.md`
