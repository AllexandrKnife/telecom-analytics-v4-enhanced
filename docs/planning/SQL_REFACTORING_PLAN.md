# План SQL рефакторинга проекта PandasAI_Project_v3

**Дата создания:** 2026-01-15  
**Статус:** Черновик для обсуждения  
**Автор:** Cascade AI

---

## 🎯 Цель рефакторинга

Внедрить SQL-подход (DuckDB/SQLite) для **тяжёлых аналитических операций** (агрегации, join'ы, window functions), сохранив Pandas для ETL и финального форматирования.

### ❌ Что НЕ является целью
- Полная замена Pandas на SQL (доказано неэффективно)
- Ускорение любой ценой (приоритет: надёжность > скорость)
- Рефакторинг ради рефакторинга

---

## 📊 Текущее состояние проекта

### Архитектура данных
```
Excel (426k строк) 
  → Pandas ETL (io.py, 1107 строк)
  → Pandas агрегации (contract_diagnostics.py, 1233 строки)
  → Excel отчёт (5 диагностических листов)
```

### Производительность (baseline)
- **Время выполнения:** 46.46s на 207k строках после фильтрации
- **Узкие места:**
  1. `_clean_numeric_columns()` — 33.77s (40% времени) — строковые операции
  2. `normalize_branch_series()` — 16.77s (20%) — нормализация филиалов
  3. `_detect_quality_issues()` — 16.32s (19%) — валидация данных
  4. Агрегации в `contract_diagnostics.py` — ~10-15s

### Ключевые операции (кандидаты для SQL)
1. **Агрегации по контрактам** (`build_contracts_rf_summary`):
   - `groupby([COL_CONTRACT]).agg({...})` — 73 вызова
   - Множественные merge для флагов/счётчиков
   
2. **Агрегации по филиалам** (`build_contract_branch_matrix`):
   - `groupby([COL_CONTRACT, COL_BRANCH_COST]).agg({...})`
   - Вычисление отклонений маржи
   
3. **Детализация каналов** (`build_contract_channels_detail`):
   - Сложные группировки с mode/nunique
   - Window functions для ранжирования

4. **Детекция аномалий** (`rent_anomaly.py`):
   - IQR расчёты через `groupby.transform()`
   - Статистические агрегации

---

## 🔬 Предварительный анализ: SQL vs Pandas

### ✅ Где SQL будет эффективен
1. **Множественные join'ы** — SQL оптимизатор лучше Pandas
2. **Window functions** — `RANK()`, `ROW_NUMBER()`, `LAG()` быстрее `transform()`
3. **Сложные GROUP BY с HAVING** — декларативный синтаксис
4. **Аналитические запросы** — CTEs для читаемости

### ❌ Где SQL будет медленнее
1. **Строковые операции** — `str.replace()`, `str.strip()` (Pandas оптимизирован)
2. **Конверсия DataFrame ↔ SQL** — overhead (доказано в OPTIMIZATION_FINAL_REPORT.md)
3. **Малые датасеты** (<10k строк) — overhead больше выигрыша
4. **ETL с условной логикой** — Pandas более гибкий

---

## 📋 План внедрения (поэтапный)

### Фаза 0: Подготовка инфраструктуры (2-3 часа)

#### 0.1. Выбор SQL движка
**Рекомендация:** DuckDB (не SQLite)

**Обоснование:**
- ✅ Нативная интеграция с Pandas/Arrow (zero-copy)
- ✅ Аналитические функции (window, CTEs)
- ✅ Параллельные запросы
- ✅ In-memory + persistent режимы
- ❌ SQLite: слабая поддержка аналитики, медленные агрегации

**Действия:**
```python
# analysis_v2/core/sql_engine.py
import duckdb
from pathlib import Path
from typing import Optional
import pandas as pd

class SQLEngine:
    """Обёртка над DuckDB для аналитических запросов."""
    
    def __init__(self, db_path: Optional[Path] = None):
        """
        Args:
            db_path: Путь к БД (None = in-memory)
        """
        self.conn = duckdb.connect(str(db_path) if db_path else ':memory:')
        self._setup_extensions()
    
    def _setup_extensions(self):
        """Настройка расширений DuckDB."""
        # Оптимизация для аналитики
        self.conn.execute("SET threads TO 4")
        self.conn.execute("SET memory_limit = '2GB'")
    
    def register_dataframe(self, df: pd.DataFrame, name: str):
        """Регистрирует DataFrame как SQL таблицу (zero-copy)."""
        self.conn.register(name, df)
    
    def query(self, sql: str) -> pd.DataFrame:
        """Выполняет SQL запрос и возвращает DataFrame."""
        return self.conn.execute(sql).df()
    
    def close(self):
        """Закрывает соединение."""
        self.conn.close()
```

#### 0.2. Конфигурация
```python
# analysis_v2/config/__init__.py
USE_SQL_ENGINE = os.getenv("ANALYSIS_V2_USE_SQL", "0") == "1"
SQL_DB_PATH = None  # In-memory по умолчанию
SQL_THREAD_COUNT = 4
SQL_MEMORY_LIMIT = "2GB"
```

#### 0.3. Baseline тесты
- Создать `tests/performance/test_sql_vs_pandas.py`
- Замерить текущую производительность агрегаций
- Установить критерий успеха: **не медленнее +5%**

---

### Фаза 1: Пилот на одной функции (4-6 часов)

#### 1.1. Целевая функция: `build_contracts_rf_summary`

**Почему эта функция:**
- ✅ Чистая аналитика (groupby + agg)
- ✅ Множественные merge
- ✅ Нет сложной ETL-логики
- ✅ Хорошо покрыта тестами

**Текущая реализация (Pandas):**
```python
# ~100 строк кода
# Множественные groupby + merge
contracts_rf = work.groupby(COL_CONTRACT).agg({...})
contracts_rf = contracts_rf.merge(segment_mode, ...)
contracts_rf = contracts_rf.merge(strategic_flags, ...)
# ... ещё 5-7 merge
```

**SQL реализация (DuckDB):**
```sql
-- analysis_v2/core/sql/contracts_rf_summary.sql
WITH base_agg AS (
    SELECT 
        "Контракт",
        SUM("Выручка контракта") AS "Выручка_год",
        SUM("Затраты контракта") AS "Затраты_год",
        COUNT(DISTINCT "Филиал затрат") AS "Количество_филиалов",
        COUNT(DISTINCT "Канал") AS "Количество_каналов",
        BOOL_OR(can_disconnect) AS can_disconnect,
        BOOL_OR(can_move_to_own) AS can_move_to_own,
        BOOL_OR(can_move_to_cheaper) AS can_move_to_cheaper
    FROM df_channels
    WHERE NOT COALESCE(is_phantom, FALSE)
    GROUP BY "Контракт"
),
segment_mode AS (
    SELECT 
        "Контракт",
        MODE() WITHIN GROUP (ORDER BY "Сегмент") AS "Сегмент"
    FROM df_channels
    WHERE NOT COALESCE(is_phantom, FALSE)
    GROUP BY "Контракт"
),
strategic_flag AS (
    SELECT 
        "Контракт",
        BOOL_OR(UPPER("Сегмент") IN ('B2B', 'B2G', 'СТРАТЕГИЧЕСКИЙ')) AS "Стратегический"
    FROM df_channels
    WHERE NOT COALESCE(is_phantom, FALSE)
    GROUP BY "Контракт"
),
contract_region AS (
    SELECT DISTINCT ON ("Контракт")
        "Контракт",
        "Регион выручки" AS "Регион контракта",
        "Филиал выручки" AS "Филиал контракта"
    FROM df_channels
    WHERE NOT COALESCE(is_phantom, FALSE)
    ORDER BY "Контракт", "Выручка контракта" DESC
)
SELECT 
    b.*,
    s."Сегмент",
    sf."Стратегический",
    cr."Регион контракта",
    cr."Филиал контракта",
    -- Вычисляемые поля
    (b."Выручка_год" - b."Затраты_год") AS "Маржа_контракта_руб",
    CASE 
        WHEN b."Выручка_год" > 0 THEN 
            ((b."Выручка_год" - b."Затраты_год") / b."Выручка_год" * 100.0)
        ELSE NULL
    END AS "Маржа_контракта_%"
FROM base_agg b
LEFT JOIN segment_mode s USING ("Контракт")
LEFT JOIN strategic_flag sf USING ("Контракт")
LEFT JOIN contract_region cr USING ("Контракт")
```

**Обёртка Python:**
```python
# analysis_v2/core/contract_diagnostics_sql.py
from pathlib import Path
from .sql_engine import SQLEngine

SQL_DIR = Path(__file__).parent / "sql"

def build_contracts_rf_summary_sql(
    df_channels: pd.DataFrame,
    engine: SQLEngine
) -> pd.DataFrame:
    """SQL-версия build_contracts_rf_summary."""
    
    # Регистрируем DataFrame (zero-copy)
    engine.register_dataframe(df_channels, "df_channels")
    
    # Читаем SQL из файла
    sql_path = SQL_DIR / "contracts_rf_summary.sql"
    sql = sql_path.read_text(encoding='utf-8')
    
    # Выполняем запрос
    result = engine.query(sql)
    
    # Пост-обработка (типы, fillna)
    result['Количество_филиалов'] = result['Количество_филиалов'].fillna(0).astype(int)
    result['Стратегический'] = result['Стратегический'].fillna(False)
    
    return result
```

#### 1.2. A/B тестирование
```python
# tests/performance/test_contracts_rf_summary_sql.py
import pytest
import time
from analysis_v2.core.contract_diagnostics import build_contracts_rf_summary
from analysis_v2.core.contract_diagnostics_sql import build_contracts_rf_summary_sql

def test_sql_vs_pandas_performance(sample_data_207k):
    """Сравнение производительности SQL vs Pandas."""
    
    # Pandas версия
    start = time.perf_counter()
    result_pandas = build_contracts_rf_summary(sample_data_207k)
    time_pandas = time.perf_counter() - start
    
    # SQL версия
    engine = SQLEngine()
    start = time.perf_counter()
    result_sql = build_contracts_rf_summary_sql(sample_data_207k, engine)
    time_sql = time.perf_counter() - start
    engine.close()
    
    # Проверка идентичности результатов
    pd.testing.assert_frame_equal(
        result_pandas.sort_values('Контракт').reset_index(drop=True),
        result_sql.sort_values('Контракт').reset_index(drop=True),
        check_dtype=False
    )
    
    # Проверка производительности
    speedup = time_pandas / time_sql
    print(f"Pandas: {time_pandas:.2f}s, SQL: {time_sql:.2f}s, Speedup: {speedup:.2f}x")
    
    # Критерий успеха: SQL не медленнее +5%
    assert time_sql <= time_pandas * 1.05, f"SQL медленнее на {(time_sql/time_pandas - 1)*100:.1f}%"
```

#### 1.3. Критерии успеха Фазы 1
- ✅ Результаты идентичны Pandas версии (все тесты зелёные)
- ✅ Производительность: не медленнее +5%
- ✅ Код читаемее (SQL декларативный)
- ✅ Нет регрессий в пайплайне

**Если критерии НЕ выполнены → ОТКАТ, SQL не подходит для этой задачи**

---

### Фаза 2: Расширение на остальные агрегации (6-8 часов)

#### 2.1. Целевые функции (в порядке приоритета)

1. **`build_contract_branch_matrix`** (средний приоритет)
   - Агрегация по контракту + филиал
   - Вычисление отклонений маржи
   - SQL: window functions для отклонений

2. **`build_contract_channels_detail`** (низкий приоритет)
   - Сложные группировки с mode
   - Уже оптимизирована в Polars версии
   - SQL: может быть медленнее из-за mode

3. **Аномалии аренды** (`rent_anomaly.py`) (низкий приоритет)
   - IQR расчёты через window functions
   - Требует тестирования на точность

#### 2.2. Пример: `build_contract_branch_matrix` (SQL)
```sql
-- analysis_v2/core/sql/contract_branch_matrix.sql
WITH branch_agg AS (
    SELECT 
        "Контракт",
        "Филиал затрат",
        SUM("Выручка контракта") AS "Выручка_филиал",
        SUM("Затраты контракта") AS "Затраты_филиал",
        COUNT(DISTINCT "Канал") AS "Количество_каналов"
    FROM df_channels
    WHERE NOT COALESCE(is_phantom, FALSE)
    GROUP BY "Контракт", "Филиал затрат"
),
contract_totals AS (
    SELECT 
        "Контракт",
        SUM("Выручка контракта") AS "Выручка_контракт_РФ",
        SUM("Затраты контракта") AS "Затраты_контракт_РФ"
    FROM df_channels
    WHERE NOT COALESCE(is_phantom, FALSE)
    GROUP BY "Контракт"
)
SELECT 
    ba.*,
    ct."Выручка_контракт_РФ",
    ct."Затраты_контракт_РФ",
    -- Маржа филиала
    (ba."Выручка_филиал" - ba."Затраты_филиал") AS "Маржа_филиал_руб",
    CASE 
        WHEN ba."Выручка_филиал" > 0 THEN 
            ((ba."Выручка_филиал" - ba."Затраты_филиал") / ba."Выручка_филиал" * 100.0)
        ELSE NULL
    END AS "Маржа_филиал_%",
    -- Маржа контракта (РФ)
    CASE 
        WHEN ct."Выручка_контракт_РФ" > 0 THEN 
            ((ct."Выручка_контракт_РФ" - ct."Затраты_контракт_РФ") / ct."Выручка_контракт_РФ" * 100.0)
        ELSE NULL
    END AS "Маржа_контракт_%",
    -- Отклонение маржи филиала от контракта
    CASE 
        WHEN ba."Выручка_филиал" > 0 AND ct."Выручка_контракт_РФ" > 0 THEN 
            ((ba."Выручка_филиал" - ba."Затраты_филиал") / ba."Выручка_филиал" * 100.0) -
            ((ct."Выручка_контракт_РФ" - ct."Затраты_контракт_РФ") / ct."Выручка_контракт_РФ" * 100.0)
        ELSE NULL
    END AS "Отклонение_маржи_пп"
FROM branch_agg ba
LEFT JOIN contract_totals ct USING ("Контракт")
```

---

### Фаза 3: Интеграция в пайплайн (2-3 часа)

#### 3.1. Условное использование SQL
```python
# analysis_v2/core/contract_diagnostics.py
from ..config import USE_SQL_ENGINE
from .sql_engine import SQLEngine
from .contract_diagnostics_sql import (
    build_contracts_rf_summary_sql,
    build_contract_branch_matrix_sql
)

def build_contracts_rf_summary(df_channels: pd.DataFrame) -> pd.DataFrame:
    """
    Строит сводную таблицу контрактов по РФ.
    
    Использует SQL (DuckDB) если включен флаг USE_SQL_ENGINE,
    иначе использует Pandas реализацию.
    """
    if USE_SQL_ENGINE:
        engine = SQLEngine()
        try:
            result = build_contracts_rf_summary_sql(df_channels, engine)
            log.info("Использована SQL реализация (DuckDB)")
            return result
        except Exception as e:
            log.warning(f"Ошибка в SQL реализации: {e}. Откат на Pandas.")
        finally:
            engine.close()
    
    # Fallback на Pandas
    return _build_contracts_rf_summary_pandas(df_channels)
```

#### 3.2. Флаг в конфигурации
```python
# analysis_v2/config/__init__.py
# SQL Engine (DuckDB)
USE_SQL_ENGINE = os.getenv("ANALYSIS_V2_USE_SQL", "0") == "1"
```

#### 3.3. Тестирование пайплайна
```bash
# Без SQL (baseline)
python -m analysis_v2.main

# С SQL
ANALYSIS_V2_USE_SQL=1 python -m analysis_v2.main

# Сравнение результатов
python tools/reporting/compare_reports.py output/v2/baseline.xlsx output/v2/sql_version.xlsx
```

---

### Фаза 4: Оптимизация и мониторинг (опционально, 2-4 часа)

#### 4.1. Профилирование SQL запросов
```python
# analysis_v2/core/sql_engine.py
def query_with_profiling(self, sql: str) -> tuple[pd.DataFrame, dict]:
    """Выполняет запрос с профилированием."""
    
    # Включаем профилирование
    self.conn.execute("PRAGMA enable_profiling")
    
    start = time.perf_counter()
    result = self.conn.execute(sql).df()
    elapsed = time.perf_counter() - start
    
    # Получаем план выполнения
    explain = self.conn.execute(f"EXPLAIN ANALYZE {sql}").df()
    
    return result, {
        'elapsed_seconds': elapsed,
        'explain_plan': explain
    }
```

#### 4.2. Кэширование SQL результатов
```python
# analysis_v2/core/sql_cache.py
from pathlib import Path
import hashlib

def get_sql_cache_path(sql: str, df_hash: str) -> Path:
    """Генерирует путь к кэшу для SQL запроса."""
    sql_hash = hashlib.md5(sql.encode()).hexdigest()[:8]
    return CACHE_DIR / f"sql_{sql_hash}_{df_hash}.parquet"

def cached_sql_query(engine: SQLEngine, sql: str, df: pd.DataFrame) -> pd.DataFrame:
    """Выполняет SQL запрос с кэшированием."""
    
    # Вычисляем хэш DataFrame
    df_hash = hashlib.md5(pd.util.hash_pandas_object(df).values).hexdigest()[:8]
    cache_path = get_sql_cache_path(sql, df_hash)
    
    # Проверяем кэш
    if cache_path.exists():
        log.info(f"Загружен результат SQL из кэша: {cache_path}")
        return pd.read_parquet(cache_path)
    
    # Выполняем запрос
    result = engine.query(sql)
    
    # Сохраняем в кэш
    result.to_parquet(cache_path, index=False)
    log.info(f"Результат SQL сохранён в кэш: {cache_path}")
    
    return result
```

---

## 📊 Ожидаемые результаты

### Оптимистичный сценарий (✅)
- **Производительность:** 10-20% ускорение на агрегациях
- **Читаемость:** SQL запросы декларативнее Pandas
- **Масштабируемость:** Легче добавлять новые аналитические запросы

### Реалистичный сценарий (🟡)
- **Производительность:** ±5% (в пределах погрешности)
- **Читаемость:** SQL лучше для сложных join'ов
- **Overhead:** Конверсия DataFrame ↔ DuckDB компенсирует выигрыш

### Пессимистичный сценарий (❌)
- **Производительность:** Замедление на 10-20%
- **Причина:** Overhead конверсии > выигрыш от SQL
- **Решение:** ОТКАТ, оставить Pandas

---

## ⚠️ Риски и митигация

### Риск 1: Overhead конверсии DataFrame ↔ DuckDB
**Вероятность:** Высокая  
**Митигация:**
- Использовать zero-copy регистрацию (`conn.register()`)
- Минимизировать количество конверсий
- Измерять overhead на каждом этапе

### Риск 2: Несовместимость результатов SQL vs Pandas
**Вероятность:** Средняя  
**Митигация:**
- Строгие unit-тесты с `pd.testing.assert_frame_equal()`
- Snapshot-тесты для регрессий
- Fallback на Pandas при ошибках

### Риск 3: Усложнение отладки
**Вероятность:** Средняя  
**Митигация:**
- SQL запросы в отдельных `.sql` файлах (версионирование)
- Логирование SQL запросов и планов выполнения
- Профилирование через `EXPLAIN ANALYZE`

### Риск 4: Зависимость от DuckDB
**Вероятность:** Низкая  
**Митигация:**
- DuckDB стабильный и активно развивается
- Fallback на Pandas всегда доступен
- Абстракция через `SQLEngine` (легко заменить движок)

---

## 🚫 Что НЕ переводить на SQL

### 1. ETL и очистка данных (`io.py`)
**Причина:** Pandas оптимизирован для строковых операций  
**Доказательство:** OPTIMIZATION_FINAL_REPORT.md (попытка #3: +34% замедление)

### 2. Детекция качества данных (`data_quality.py`)
**Причина:** Сложная условная логика, малые датасеты после фильтрации

### 3. Форматирование Excel (`reports/excel.py`)
**Причина:** Pandas → openpyxl пайплайн уже оптимизирован

### 4. Малые агрегации (<1000 строк)
**Причина:** Overhead конверсии > выигрыш

---

## 📈 Метрики успеха

### Обязательные (must-have)
1. ✅ **Корректность:** Все тесты зелёные, результаты идентичны Pandas
2. ✅ **Производительность:** Не медленнее +5% на baseline
3. ✅ **Стабильность:** Нет регрессий в пайплайне

### Желательные (nice-to-have)
1. 🎯 **Ускорение:** 10-20% на агрегациях
2. 🎯 **Читаемость:** SQL запросы понятнее Pandas
3. 🎯 **Масштабируемость:** Легче добавлять новые запросы

---

## 🛠️ Инструменты и зависимости

### Новые зависимости
```txt
# requirements.txt
duckdb>=0.10.0  # SQL движок для аналитики
```

### Структура проекта
```
analysis_v2/
├── core/
│   ├── sql/                          # NEW: SQL запросы
│   │   ├── __init__.py
│   │   ├── contracts_rf_summary.sql
│   │   ├── contract_branch_matrix.sql
│   │   └── contract_channels_detail.sql
│   ├── sql_engine.py                 # NEW: Обёртка над DuckDB
│   ├── sql_cache.py                  # NEW: Кэширование SQL
│   ├── contract_diagnostics_sql.py   # NEW: SQL реализации
│   └── contract_diagnostics.py       # MODIFIED: Условное использование SQL
├── config/
│   └── __init__.py                   # MODIFIED: Флаг USE_SQL_ENGINE
tests/
├── performance/                      # NEW: Тесты производительности
│   ├── test_sql_vs_pandas.py
│   └── test_contracts_rf_summary_sql.py
```

---

## 📚 Документация и обучение

### Для команды
1. **SQL Style Guide:** Стандарты написания SQL запросов
2. **Debugging Guide:** Как отлаживать SQL запросы в DuckDB
3. **Performance Guide:** Когда использовать SQL vs Pandas

### Примеры
```python
# Хороший пример: сложная аналитика
result = engine.query("""
    SELECT 
        contract,
        SUM(revenue) AS total_revenue,
        AVG(margin_pct) AS avg_margin,
        RANK() OVER (ORDER BY SUM(revenue) DESC) AS revenue_rank
    FROM df_channels
    GROUP BY contract
    HAVING SUM(revenue) > 1000000
""")

# Плохой пример: простая фильтрация (используй Pandas)
# ❌ result = engine.query("SELECT * FROM df WHERE revenue > 0")
# ✅ result = df[df['revenue'] > 0]
```

---

## 🎯 Решение: Начинать или нет?

### ✅ Аргументы ЗА
1. **Декларативность:** SQL читаемее для сложных join'ов
2. **Стандарт:** SQL знают все аналитики
3. **Масштабируемость:** Легче добавлять новые запросы
4. **Оптимизатор:** DuckDB может найти лучший план выполнения

### ❌ Аргументы ПРОТИВ
1. **Риск замедления:** Overhead конверсии (доказано на DuckDB в попытке #2)
2. **Усложнение:** Два языка вместо одного (Pandas + SQL)
3. **Текущая производительность:** 46.46s достаточно быстро
4. **Философия проекта:** "Иногда лучшая оптимизация — не оптимизировать"

---

## 🏁 Рекомендация

### Вариант A: Консервативный (рекомендуется)
**НЕ внедрять SQL** по следующим причинам:
1. Текущая производительность (46.46s) **достаточна** для бизнеса
2. Попытка #2 (DuckDB) уже показала **+8% замедление**
3. Риск регрессий **выше** потенциального выигрыша
4. Фокус на **функциональность**, а не оптимизацию

**Альтернатива:** Если критична производительность:
- Попробовать **Polars для ВСЕГО пайплайна** (потенциал 2-5x)
- Отключить детекцию качества на проде (`SKIP_QUALITY_CHECKS=True`, -19%)
- Оптимизировать IO (pyarrow для Excel, -20-30%)

### Вариант B: Экспериментальный
**Внедрить SQL только для Фазы 1** (пилот):
1. Реализовать `build_contracts_rf_summary_sql`
2. A/B тестирование на реальных данных
3. **Если ускорение <10% → ОТКАТ**
4. **Если ускорение ≥10% → продолжить Фазу 2**

**Критерий успеха:** Ускорение ≥10% при идентичных результатах

---

## 📝 Следующие шаги

### Если решено НЕ внедрять (Вариант A)
1. ✅ Принять текущую производительность
2. ✅ Сфокусироваться на новых фичах
3. ✅ Документировать решение в CONTINUITY.md

### Если решено внедрять (Вариант B)
1. ⏱️ **Фаза 0:** Подготовка инфраструктуры (2-3 часа)
2. ⏱️ **Фаза 1:** Пилот на `build_contracts_rf_summary` (4-6 часов)
3. 🎯 **Checkpoint:** A/B тестирование, решение о продолжении
4. ⏱️ **Фаза 2:** Расширение (6-8 часов) — ТОЛЬКО если Фаза 1 успешна
5. ⏱️ **Фаза 3:** Интеграция (2-3 часа)

**Общее время:** 14-20 часов (при успешном пилоте)

---

## 🔗 Связанные документы

- `docs/optimization/OPTIMIZATION_FINAL_REPORT.md` — Результаты предыдущих попыток оптимизации
- `docs/optimization/LESSONS_LEARNED.md` — Уроки из неудачных оптимизаций
- `docs/planning/GENTLE_REFACTORING_PLAN.md` — Общий план рефакторинга
- `CONTINUITY.md` — Текущее состояние проекта

---

**Версия:** 1.0  
**Дата:** 2026-01-15  
**Статус:** Ожидает решения
