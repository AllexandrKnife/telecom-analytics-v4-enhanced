# Рефакторинг логики фантомных каналов: переход на LTM

**Дата:** 2026-01-18  
**Автор:** Cascade AI  
**Статус:** В процессе

## Цель

Переписать логику определения фантомных каналов с использованием:
1. **LTM выручки** вместо месячных данных
2. **Безопасного сравнения** с нулём (tolerance)
3. **Учёта отрицательной выручки** (возвраты/корректировки)
4. **Фильтрации шума** (минимальный порог затрат)
5. **Сохранения временной детализации** для анализа

## Изменения в константах

### `analysis_v2/config/business_rules.py`

```python
# ❌ СТАРОЕ (DEPRECATED)
PHANTOM_REVENUE_THRESHOLD: Final[float] = 0.0  # revenue СТРОГО == 0
PHANTOM_COST_THRESHOLD: Final[float] = 0.0     # cost СТРОГО > 0

# ✅ НОВОЕ (LTM-based)
PHANTOM_REVENUE_LTM_THRESHOLD: Final[float] = 0.01  # Tolerance для сравнения с нулём (1 копейка)
PHANTOM_MIN_COST_LTM_THRESHOLD: Final[float] = 1000.0  # Минимум 1000 руб. за 12 мес (фильтр шума)
PHANTOM_LTM_MONTHS: Final[int] = 12  # LTM window для расчёта
```

## Изменения в SQL VIEW

### Старая логика (месячная)

```sql
BOOL_OR("Выручка" = 0 AND "Затраты" > 0) AS is_phantom
```

**Проблемы:**
- Не учитывает временную динамику (канал может быть фантомным только в некоторые месяцы)
- Строгое сравнение с нулём (не учитывает корректировки/округления)
- Нет фильтрации шума (малые затраты)
- Нет метрики severity (насколько "фантомен" канал)

### Новая логика (LTM-based)

```sql
WITH phantom_ltm_calc AS (
    -- LTM расчёт для фантомных каналов (по месяцам)
    SELECT
        "Контракт",
        "Канал",
        DATE_TRUNC('month', "date_calendar") AS month,
        SUM("Выручка") AS monthly_revenue,
        SUM("Затраты") AS monthly_cost,
        -- LTM выручка: сумма за последние 12 месяцев (включая текущий)
        SUM(SUM("Выручка")) OVER (
            PARTITION BY "Контракт", "Канал" 
            ORDER BY DATE_TRUNC('month', "date_calendar")
            ROWS BETWEEN 11 PRECEDING AND CURRENT ROW
        ) AS revenue_ltm,
        -- LTM затраты
        SUM(SUM("Затраты")) OVER (
            PARTITION BY "Контракт", "Канал" 
            ORDER BY DATE_TRUNC('month', "date_calendar")
            ROWS BETWEEN 11 PRECEDING AND CURRENT ROW
        ) AS cost_ltm,
        -- Количество месяцев в окне
        COUNT(*) OVER (
            PARTITION BY "Контракт", "Канал" 
            ORDER BY DATE_TRUNC('month', "date_calendar")
            ROWS BETWEEN 11 PRECEDING AND CURRENT ROW
        ) AS ltm_months_count
    FROM raw_data
    GROUP BY "Контракт", "Канал", DATE_TRUNC('month', "date_calendar")
), phantom_detection AS (
    -- Детекция фантомных месяцев
    SELECT
        "Контракт",
        "Канал",
        month,
        revenue_ltm,
        cost_ltm,
        ltm_months_count,
        -- Фантомный месяц: LTM выручка <= 0.01 руб (tolerance) AND LTM затраты >= 1000 руб
        CASE 
            WHEN revenue_ltm <= 0.01 AND cost_ltm >= 1000.0 THEN TRUE
            ELSE FALSE
        END AS is_phantom_month
    FROM phantom_ltm_calc
), phantom_aggregated AS (
    -- Агрегация по каналам
    SELECT
        "Контракт",
        "Канал",
        COUNT(*) AS total_months,
        SUM(CASE WHEN is_phantom_month THEN 1 ELSE 0 END) AS phantom_months,
        -- Phantom severity: доля фантомных месяцев
        CAST(SUM(CASE WHEN is_phantom_month THEN 1 ELSE 0 END) AS DOUBLE) / NULLIF(COUNT(*), 0) AS phantom_severity,
        -- Канал считается фантомным если >= 50% месяцев фантомные
        CASE 
            WHEN CAST(SUM(CASE WHEN is_phantom_month THEN 1 ELSE 0 END) AS DOUBLE) / NULLIF(COUNT(*), 0) >= 0.5 THEN TRUE
            ELSE FALSE
        END AS is_phantom
    FROM phantom_detection
    GROUP BY "Контракт", "Канал"
)
```

**Преимущества:**
- ✅ Учитывает временную динамику (LTM window)
- ✅ Безопасное сравнение с нулём (tolerance 0.01 руб)
- ✅ Фильтрация шума (минимум 1000 руб затрат за LTM)
- ✅ Метрика `phantom_severity` (доля фантомных месяцев)
- ✅ Сохранение временной детализации для анализа

## Новые колонки в `v_channels_enriched`

```sql
is_phantom BOOLEAN,              -- Канал фантомный (>= 50% месяцев)
phantom_severity DOUBLE,         -- Доля фантомных месяцев (0.0 - 1.0)
phantom_months_count INTEGER,    -- Количество фантомных месяцев
total_months_analyzed INTEGER    -- Всего месяцев в анализе
```

## Обновление VIEW для отчётов

### `v_phantom_channels`

```sql
CREATE OR REPLACE VIEW v_phantom_channels AS
SELECT 
    contract,
    channel,
    client,
    segment,
    service_type,
    cost_region,
    cost_branch,
    total_cost as cost,
    total_margin as margin,
    manager_name as sales_manager,
    phantom_severity,           -- НОВОЕ
    phantom_months_count,       -- НОВОЕ
    total_months_analyzed       -- НОВОЕ
FROM v_channels_enriched
WHERE is_phantom
ORDER BY total_cost DESC;
```

### `v_phantom_stats`

```sql
CREATE OR REPLACE VIEW v_phantom_stats AS
SELECT 
    COUNT(*) as phantom_count,
    COUNT(DISTINCT contract) as phantom_contracts,
    SUM(total_cost) as total_loss,
    AVG(total_cost) as avg_loss,
    MIN(total_cost) as min_loss,
    MAX(total_cost) as max_loss,
    AVG(phantom_severity) as avg_phantom_severity,      -- НОВОЕ
    AVG(phantom_months_count) as avg_phantom_months     -- НОВОЕ
FROM v_channels_enriched
WHERE is_phantom;
```

## Изменения в Python

### `analysis_v2/core/io.py`

Функция `detect_phantom_channels()` теперь использует LTM константы:

```python
def detect_phantom_channels(df: pl.DataFrame) -> pl.DataFrame:
    """Логирует фантомные каналы (LTM выручка <= tolerance, LTM затраты >= min_threshold)."""
    if br.COL_REVENUE not in df.columns or br.COL_COST not in df.columns:
        return df
    
    # ОБНОВЛЕНО: используем LTM константы
    phantom_mask = (
        (pl.col(br.COL_REVENUE) <= br.PHANTOM_REVENUE_LTM_THRESHOLD)
        & (pl.col(br.COL_COST) >= br.PHANTOM_MIN_COST_LTM_THRESHOLD)
        & pl.col(br.COL_COST).is_not_null()
    )
    
    phantom_df = df.filter(phantom_mask)
    if phantom_df.height > 0:
        loss = float(phantom_df[br.COL_COST].sum())
        unique_contracts = 0
        if "Контракт" in phantom_df.columns:
            unique_contracts = phantom_df["Контракт"].n_unique()
        logger.warning(
            "👻 Фантомные каналы (LTM-based): %d строк | %d контрактов | Убыток: %,.2f руб",
            phantom_df.height,
            unique_contracts,
            loss,
        )
    return df
```

## Unit-тесты

### `tests/test_phantom_channels_ltm.py`

```python
def test_phantom_ltm_calculation():
    """Тест LTM расчёта для фантомных каналов."""
    # Создать тестовые данные с временной динамикой
    # Проверить корректность LTM window
    # Проверить tolerance
    # Проверить фильтрацию шума
    pass

def test_phantom_severity():
    """Тест метрики phantom_severity."""
    # Канал с 100% фантомных месяцев -> severity = 1.0
    # Канал с 50% фантомных месяцев -> severity = 0.5
    # Канал с 0% фантомных месяцев -> severity = 0.0
    pass

def test_phantom_threshold():
    """Тест порога 50% для is_phantom."""
    # severity >= 0.5 -> is_phantom = TRUE
    # severity < 0.5 -> is_phantom = FALSE
    pass
```

## Ожидаемые результаты

### До рефакторинга
- Фантомных каналов: 10,443 (убыток 964.04 млрд руб)

### После рефакторинга
- Ожидается **снижение** количества фантомных каналов за счёт:
  - Фильтрации шума (затраты < 1000 руб)
  - Учёта временной динамики (каналы с частичной выручкой)
  - Tolerance для корректировок/округлений

## Статус

- ✅ Константы обновлены
- ✅ SQL VIEW создан (`analytics_queries_v2_ltm.sql`)
- ✅ Backup старого SQL создан
- ⏳ Интеграция в основной SQL файл
- ⏳ Обновление Python кода
- ⏳ Unit-тесты
- ⏳ Запуск пайплайна и проверка результатов
