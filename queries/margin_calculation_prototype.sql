-- ============================================================================
-- ПРОТОТИП: SQL VIEW для расчёта маржи (портирование из v3/margin_utils.py)
-- ============================================================================
-- Тест производительности на 426K строк перед портированием остального кода
-- ============================================================================

-- Константа: минимальная выручка для расчёта маржи в %
-- В v3: MIN_REVENUE_FOR_MARGIN_PCT = 1000.0 руб
-- При выручке ниже этого порога маржа в % не вычисляется (возвращается NULL)

-- ============================================================================
-- VIEW: Расчёт маржи с обработкой edge cases
-- ============================================================================

CREATE OR REPLACE VIEW v_margin_calculation AS
SELECT 
    *,
    -- Маржа в рублях (всегда вычисляется)
    ("Выручка" - "Затраты") as margin_rub_calculated,
    
    -- Маржа в процентах (с обработкой edge cases)
    CASE
        -- Edge case 1: NaN значения
        WHEN "Выручка" IS NULL OR "Затраты" IS NULL THEN NULL
        
        -- Edge case 2: Нулевая или отрицательная выручка
        WHEN "Выручка" <= 0 THEN NULL
        
        -- Edge case 3: Слишком маленькая выручка (избегаем абсурдных значений)
        WHEN "Выручка" <= 1000 THEN NULL
        
        -- Нормальный расчёт: (revenue - cost) / revenue * 100
        ELSE (("Выручка" - "Затраты") / "Выручка") * 100
    END as margin_pct_calculated,
    
    -- Клиппинг маржи в диапазоне [-200%, 200%]
    CASE
        WHEN "Выручка" IS NULL OR "Затраты" IS NULL THEN NULL
        WHEN "Выручка" <= 0 THEN NULL
        WHEN "Выручка" <= 1000 THEN NULL
        WHEN (("Выручка" - "Затраты") / "Выручка") * 100 < -200 THEN -200.0
        WHEN (("Выручка" - "Затраты") / "Выручка") * 100 > 200 THEN 200.0
        ELSE (("Выручка" - "Затраты") / "Выручка") * 100
    END as margin_pct_safe,
    
    -- Флаги для диагностики
    CASE WHEN "Выручка" <= 0 THEN true ELSE false END as has_invalid_revenue,
    CASE WHEN "Выручка" > 0 AND "Выручка" <= 1000 THEN true ELSE false END as has_low_revenue,
    CASE 
        WHEN "Выручка" > 1000 AND (("Выручка" - "Затраты") / "Выручка") * 100 < -200 THEN true 
        WHEN "Выручка" > 1000 AND (("Выручка" - "Затраты") / "Выручка") * 100 > 200 THEN true
        ELSE false 
    END as has_extreme_margin

FROM raw_data;

-- ============================================================================
-- VIEW: Статистика по маржинальности (для проверки производительности)
-- ============================================================================

CREATE OR REPLACE VIEW v_margin_stats AS
SELECT 
    COUNT(*) as total_rows,
    
    -- Статистика по валидности данных
    SUM(CASE WHEN has_invalid_revenue THEN 1 ELSE 0 END) as invalid_revenue_count,
    SUM(CASE WHEN has_low_revenue THEN 1 ELSE 0 END) as low_revenue_count,
    SUM(CASE WHEN has_extreme_margin THEN 1 ELSE 0 END) as extreme_margin_count,
    
    -- Статистика по маржинальности
    AVG(margin_pct_safe) as avg_margin_pct,
    MIN(margin_pct_safe) as min_margin_pct,
    MAX(margin_pct_safe) as max_margin_pct,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY margin_pct_safe) as median_margin_pct,
    
    -- Распределение по диапазонам маржи
    SUM(CASE WHEN margin_pct_safe < -50 THEN 1 ELSE 0 END) as margin_below_minus_50,
    SUM(CASE WHEN margin_pct_safe >= -50 AND margin_pct_safe < 0 THEN 1 ELSE 0 END) as margin_minus_50_to_0,
    SUM(CASE WHEN margin_pct_safe >= 0 AND margin_pct_safe < 10 THEN 1 ELSE 0 END) as margin_0_to_10,
    SUM(CASE WHEN margin_pct_safe >= 10 AND margin_pct_safe < 30 THEN 1 ELSE 0 END) as margin_10_to_30,
    SUM(CASE WHEN margin_pct_safe >= 30 THEN 1 ELSE 0 END) as margin_above_30

FROM v_margin_calculation;

-- ============================================================================
-- VIEW: Контракты с проблемной маржинальностью
-- ============================================================================

CREATE OR REPLACE VIEW v_problematic_margins AS
SELECT 
    "Контракт" as contract,
    "Наименование клиента" as client,
    "Сегмент" as segment,
    COUNT(*) as channel_count,
    SUM("Выручка") as total_revenue,
    SUM("Затраты") as total_cost,
    AVG(margin_pct_safe) as avg_margin_pct,
    SUM(CASE WHEN has_invalid_revenue THEN 1 ELSE 0 END) as invalid_revenue_channels,
    SUM(CASE WHEN has_extreme_margin THEN 1 ELSE 0 END) as extreme_margin_channels
FROM v_margin_calculation
GROUP BY "Контракт", "Наименование клиента", "Сегмент"
HAVING 
    SUM(CASE WHEN has_invalid_revenue THEN 1 ELSE 0 END) > 0
    OR SUM(CASE WHEN has_extreme_margin THEN 1 ELSE 0 END) > 0
    OR AVG(margin_pct_safe) < -50
ORDER BY avg_margin_pct ASC;

-- ============================================================================
-- ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ
-- ============================================================================
-- Запустить эти запросы для проверки скорости на 426K строк:
--
-- 1. Базовая статистика (должно быть быстро, ~100ms):
--    SELECT * FROM v_margin_stats;
--
-- 2. Проблемные контракты (должно быть быстро с GROUP BY, ~200ms):
--    SELECT * FROM v_problematic_margins LIMIT 100;
--
-- 3. Полная таблица с маржой (может быть медленно, ~1-2 сек):
--    SELECT * FROM v_margin_calculation LIMIT 1000;
--
-- ============================================================================
