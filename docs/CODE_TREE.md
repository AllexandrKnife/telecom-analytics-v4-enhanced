# Дерево кода проекта PandasAI_Project_v4_SQL

## Общая структура проекта

```
PandasAI_Project_v4_SQL/
├── analysis_v2/                     # Основной код анализа (v4)
│   ├── config/                      # Конфигурация и бизнес-правила
│   │   ├── __init__.py
│   │   └── business_rules.py        # Определение колонок, правил, форматов
│   ├── core/                        # Ядро системы
│   │   ├── __init__.py
│   │   ├── anomaly_detection.py     # ML-детекция аномалий контрактов
│   │   ├── data_validation.py       # Валидация данных (Pandera схемы)
│   │   ├── database.py              # Управление DuckDB
│   │   ├── io.py                    # Загрузка/сохранение данных
│   │   ├── queries.py               # SQL-запросы к DuckDB
│   │   └── rent_anomaly_detection.py # ML-детекция арендных аномалий
│   ├── reports/                     # Генерация отчётов
│   │   ├── __init__.py
│   │   ├── conditional_formatting.py # Условное форматирование Excel
│   │   ├── excel_reporter.py        # Основной генератор Excel
│   │   └── renderers/               # Рендереры (если есть)
│   └── utils/                       # Утилиты
│       └── __init__.py
├── queries/                         # SQL-запросы
│   ├── analytics_queries.sql        # Основные аналитические VIEW
│   └── margin_calculation_prototype.sql
├── tools/                           # Инструменты и скрипты
│   ├── main_pipeline.py             # Основной пайплайн анализа
│   ├── debug_*.py                   # Отладочные скрипты
│   ├── test_*.py                    # Тесты компонентов
│   └── explore_data.py              # Исследование данных
├── scripts/                         # Вспомогательные скрипты
│   ├── check_*.py                   # Скрипты проверки
│   ├── compare_*.py                 # Скрипты сравнения v3 vs v4
│   ├── analyze_*.py                # Анализ конкретных аспектов
│   └── verify_*.py                 # Верификация исправлений
├── tests/                           # Тесты
├── docs/                            # Документация
├── input/                           # Входные данные
├── output/                          # Выходные отчёты
├── cache/                           # Кэш данных
└── logs/                            # Логи выполнения
```

## Подробное описание модулей

### 1. analysis_v2/ - Основной код

#### config/business_rules.py
- Определяет константы и бизнес-правила
- Названия листов Excel
- Порядок и названия колонок для каждого листа
- Форматы данных (валюта, проценты, числа)

#### core/ - Ядро системы

**database.py**
- `DuckDBManager` - управление соединением с DuckDB
- Создание и выполнение SQL-запросов
- Интеграция с Polars через DuckDB

**io.py**
- Загрузка Excel файлов
- Валидация данных с помощью Pandera
- Преобразование типов данных
- Кэширование в Parquet

**queries.py**
- Обёртки над SQL VIEW из analytics_queries.sql
- Методы для получения данных:
  - `get_basic_stats()`
  - `get_stats_by_segment()`
  - `get_quality_metrics()`
  - `get_anomalous_contracts()`
  - `get_phantom_channels()`
  - и др.

**anomaly_detection.py**
- ML-детекция аномальных контрактов
- Использует Isolation Forest
- Генерирует `contract_ml_score` и `is_contract_anomaly`

**rent_anomaly_detection.py**
- ML-детекция аномалий аренды каналов
- Использует Isolation Forest
- Генерирует `rent_ml_score` и `rent_anomaly_ml`

#### reports/excel_reporter.py
- Основная функция `generate_excel_report()`
- Создание всех листов Excel:
  - 01_Аномальные_контракты
  - 02_Аномальные_каналы
  - 03_Фантомные_каналы
  - 04_Межрегиональные_убытки
  - 05_Межрегиональные_каналы
- Применение форматов и условного форматирования

### 2. queries/analytics_queries.sql

**Основные VIEW:**
- `raw_data` - исходные данные
- `v_basic_stats` - базовая статистика
- `v_stats_by_segment` - статистика по сегментам
- `v_quality_metrics` - метрики качества
- `v_channels_enriched` - обогащённые данные по каналам
- `v_contracts_summary` - сводка по контрактам
- `v_anomalous_contracts` - аномальные контракты
- `v_phantom_channels` - фантомные каналы
- `v_contract_channels_detail` - детализация каналов
- `v_anomalous_channels` - аномальные каналы

### 3. tools/main_pipeline.py

**Основной пайплайн:**
1. Загрузка данных
2. Валидация
3. Создание VIEW в DuckDB
4. ML-детекция аномалий
5. Генерация Excel отчёта
6. Сохранение результатов

### 4. scripts/ - Вспомогательные скрипты

**Категории скриптов:**
- `check_*.py` - проверка конкретных проблем
- `compare_*.py` - сравнение v3 и v4
- `analyze_*.py` - анализ аспектов
- `verify_*.py` - верификация исправлений

## Поток данных

```
Excel файл → io.py → DuckDB → analytics_queries.sql → queries.py → ML-детекция → excel_reporter.py → Excel отчёт
```

## Ключевые зависимости

- **DuckDB** - SQL аналитика
- **Polars** - обработка данных
- **Pandera** - валидация схем
- **scikit-learn** - ML-детекция
- **xlsxwriter** - генерация Excel

## Файлы конфигурации

- `.env` - переменные окружения
- `requirements.txt` - зависимости Python
- `.gitignore` - исключения Git
- `AGENTS.MD` - правила для AI-агентов
- `CONTINUITY.md` - журнал непрерывности
