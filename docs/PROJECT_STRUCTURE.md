# Структура проекта PandasAI_Project_v3

## Описание проекта
Проект для анализа данных и генерации Excel-отчётов с использованием PandasAI.

## Основные директории

### `/analysis_v2/` - Основной код проекта
- `core/` - основная бизнес-логика
- `reports/` - генерация отчётов
- `config/` - конфигурация
- `tests/` - тесты

### `/docs/` - Документация
- `analysis_v2/` - документация по текущей версии
- `planning/` - планы развития
- `reports/` - документация по отчётам
- `legacy/` - устаревшая документация

### `/tools/` - Утилиты и скрипты (разложены по категориям)
- `audit/` — аудит данных и Excel (например, `audit_excel.py`)
- `validation/` — проверки/валидация отчётов (ex-`temp/*`, `check_*`, `validate_*`, `test_polars_pipeline.py`)
- `reporting/` — анализ логики и сравнение отчётов (`analyze_report_logic.py`, `compare_reports.py`, `inspect_excel.py`)
- `profiling/` — профилирование (`analyze_profile.py`, `measure_performance.py`, `profile_load_and_clean.py`)
- `generation/` — генерация тестовых данных (`create_test_excel.py`)
- `import_export/` — импорт/экспорт (`import_excel_to_cache_db.py`, `import_russia_to_mcp_sqlite_fixed.py`, `export_project_to_usb.ps1`)
- `caches/` — отладка кэшей (`debug_caches.py`)

### `/temp/` - Временные файлы
Перенесены в `tools/validation/` (папка пустая, оставлена как sandbox).

### `/input/` - Входные данные
- `test_13_Россия_01_11_25.xlsx` - тестовые данные

### `/output/` - Выходные данные
- `v2/` - сгенерированные отчёты

### `/cache/` - Кэш
- `v2/` - кэшированные данные

## Файлы конфигурации
- `.env` - переменные окружения
- `requirements.txt` - зависимости Python
- `.cursorrules` - правила для Cursor IDE
- `CONTINUITY.md` - текущий статус проекта

## Запуск проекта
```bash
# Активация виртуального окружения
.venv\Scripts\Activate.ps1

# Запуск анализа
python -m analysis_v2.main

# Запуск тестов
pytest
```

## Важные файлы
- `CONTINUITY.md` - актуальный статус и план работ
- `docs/analysis_v2_README.md` - подробная документация
- `docs/planning/PLAN_ISPRAVLENIY.md` - план исправлений
