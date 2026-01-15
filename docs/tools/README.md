# Документация по инструментам

Эта папка содержит документацию по скриптам-инструментам проекта (сами скрипты лежат в `../tools/`).

## 📚 Документация

- **`tools_create_test_excel.md`** — Создание тестовых Excel-файлов

## 🗂️ Категории инструментов (`../tools/`)

- `audit/` — аудит Excel и данных: `audit_excel.py`, `audit_sheets.py`, `audit_deleted_data.py`
- `validation/` — проверки и диагностика: `check_*`, `validate_*`, `final_validation.py`, `test_polars_pipeline.py`
- `reporting/` — логика отчётов и сравнение: `analyze_report_logic.py`, `compare_reports.py`, `inspect_excel.py`
- `profiling/` — профилирование: `analyze_profile.py`, `measure_performance.py`, `profile_load_and_clean.py`
- `generation/` — генерация тестовых данных: `create_test_excel.py`
- `import_export/` — импорт/экспорт и переносы: `import_excel_to_cache_db.py`, `import_russia_to_mcp_sqlite_fixed.py`, `export_project_to_usb.ps1`
- `caches/` — отладка кэшей: `debug_caches.py`

## 🚀 Использование

Запуск из корня проекта:

```bash
python tools/<категория>/<скрипт>.py [параметры]
```

Примеры:
- `python tools/reporting/analyze_report_logic.py`
- `python tools/validation/check_column_order.py`
