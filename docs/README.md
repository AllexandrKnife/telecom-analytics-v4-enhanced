# Документация проекта Economic Security

**Телеком-аналитика | Data Quality | BI Reports**

---

## 🎯 Быстрый старт

- **Новичкам:** Начните с [`architecture/PROJECT_OVERVIEW.md`](architecture/PROJECT_OVERVIEW.md)
- **Разработчикам:** См. [`planning/GENTLE_REFACTORING_PLAN.md`](planning/GENTLE_REFACTORING_PLAN.md)
- **Оптимизация:** См. [`optimization/LESSONS_LEARNED.md`](optimization/LESSONS_LEARNED.md)

---

## 📂 Структура документации

### 🏗️ [`architecture/`](architecture/) — Архитектура проекта
- [`PROJECT_OVERVIEW.md`](architecture/PROJECT_OVERVIEW.md) — Общий обзор, компоненты, архитектура
- [`PROJECT_REVIEW.md`](architecture/PROJECT_REVIEW.md) — Краткое ревью текущего состояния
- [`PROJECT_REVIEW_DETAILED.md`](architecture/PROJECT_REVIEW_DETAILED.md) — Детальное ревью (v3.0)

### 📊 [`reports/`](reports/) — Отчёты и аналитика
- [`analysis_description.md`](reports/analysis_description.md) — Бизнес-логика анализа данных
- [`ANOMALY_DETECTION_IMPROVEMENTS.md`](reports/ANOMALY_DETECTION_IMPROVEMENTS.md) — Улучшения детекции аномалий

### 📋 [`planning/`](planning/) — Планирование и рефакторинг
- [`GENTLE_REFACTORING_PLAN.md`](planning/GENTLE_REFACTORING_PLAN.md) — План рефакторинга (v2.1, скорректирован)
- [`PHASE_3_COMPLETION_REPORT.md`](planning/PHASE_3_COMPLETION_REPORT.md) — Отчёт о завершении Фазы 3

### ⚡ [`optimization/`](optimization/) — Производительность
- [`LESSONS_LEARNED.md`](optimization/LESSONS_LEARNED.md) — **Уроки из экспериментов** ⭐
- [`OPTIMIZATION_FINAL_REPORT.md`](optimization/OPTIMIZATION_FINAL_REPORT.md) — Финальный отчёт
- [`OPTIMIZATION_RESULTS.md`](optimization/OPTIMIZATION_RESULTS.md) — Результаты DuckDB
- [`PERFORMANCE_COMPARISON_RESULTS.md`](optimization/PERFORMANCE_COMPARISON_RESULTS.md) — Сравнение подходов

### 📁 Другие папки
- [`analysis_v2/`](analysis_v2/) — Документация модуля analysis_v2
- [`legacy/`](legacy/) — Устаревшая документация (архив)

---

## 🔑 Ключевые решения (2026-01-15)
- **`PLAN_ISPRAVLENIY.md`** — План исправлений и приоритеты
- **`ACTION_PLAN_CODE_DOCS_SYNC.md`** — План синхронизации кода и документации

### 🛠️ tools — Документация по инструментам

[См. папку `tools/`](./tools/)

- **Категории:** `audit/`, `validation/`, `reporting/`, `profiling/`, `generation/`, `import_export/`, `caches/`
- **`tools_create_test_excel.md`** — Документация по созданию тестовых Excel-файлов

### 📚 legacy — Устаревшая документация

[См. папку `legacy/`](./legacy/)

- **`LEGACY_CODE.md`** — Документация по устаревшему коду
- **`economic_effects_calculation.md`** — Расчет экономических эффектов (устаревший)
- **`Прогноз_экономии_каналы_b2b.md`** — Прогноз экономии по каналам B2B (устаревший)

## 🚀 Быстрый старт

Для начала работы с проектом начните с:
1. **`PROJECT_OVERVIEW.md`** — общее описание проекта
2. **`analysis_v2_README.md`** — инструкция по запуску
3. **`analysis_v2_ARCHITECTURE.md`** — понимание архитектуры
4. **`analysis_v2_BUSINESS_LOGIC.md`** — понимание бизнес-логики
5. **`reports/REPORT_COLUMNS_BUSINESS_ORDER.md`** — понимание порядка колонок в отчетах

## 📊 Структура отчетов

Описание структуры Excel-отчетов и листов:
- **`analysis_v2/analysis_v2_REPORT_SHEETS.md`** — детальное описание всех листов

## 🛠️ Инструменты и скрипты

Все скрипты-инструменты находятся в папке `tools/`:
- **`analyze_report_logic.py`** — Анализ бизнес-логики формирования листов и диагностика пустых колонок
- **`audit_excel.py`** — Аудит Excel-отчетов
- **`audit_sheets.py`** — Аудит листов отчета
- **`check_anomalies.py`** — Проверка аномалий
- **`debug_anomalies.py`** — Отладка аномалий
- **`debug_caches.py`** — Отладка кэшей
- **`inspect_excel.py`** — Инспекция Excel-файлов
- **`create_test_excel.py`** — Создание тестовых Excel-файлов
- **`export_project_to_usb.ps1`** — Экспорт проекта на USB

## ⚙️ Конфигурация

Настройки и параметры находятся в коде:
- Пороги маржи: `analysis_v2/config/margins.py`
- Общие настройки: `analysis_v2/config/__init__.py`

## 📊 Текущее состояние проекта

### ✅ Выполненные улучшения
- **Бизнес-порядок колонок:** Применён для всех листов 01-05 (Кто → Проблема → Деньги → Детали → География)
- **Заполнение пустых колонок:** Исправлены критические колонки на листах 01-05
- **Устранение предупреждений:** Убраны pandas FutureWarning
- **Структура проекта:** Скрипты перенесены в `tools/`, документация — в `docs/`

### 📋 Приоритеты исправлений
См. **`planning/PLAN_ISPRAVLENIY.md`** для актуального плана исправлений и приоритетов по заполнению колонок.
