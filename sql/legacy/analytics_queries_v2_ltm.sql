-- ============================================================================
-- SQL ЗАПРОСЫ ДЛЯ АНАЛИТИКИ ТЕЛЕКОМ ДАННЫХ (v2 с LTM для фантомных каналов)
-- ============================================================================
-- Проект: PandasAI_Project_v4_SQL
-- Назначение: Переиспользуемые SQL запросы для DuckDB с LTM-based phantom detection
-- Дата создания: 2026-01-18
-- Изменения: Добавлена LTM логика для фантомных каналов с tolerance и phantom_severity
-- ============================================================================

-- ============================================================================
-- ENRICHED CHANNELS VIEW с LTM-based Phantom Detection
-- ============================================================================
CREATE OR REPLACE VIEW v_channels_enriched AS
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
        -- Количество месяцев в окне (для корректного расчёта при < 12 месяцев данных)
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
), channel_base AS (
    SELECT
        "Контракт" AS contract,
        "Канал" AS channel,
        ANY_VALUE("Наименование клиента") AS client,
        ANY_VALUE("Сегмент") AS segment,
        ANY_VALUE("ФИО Sales Manage") AS manager_name,
        -- Приоритетный выбор регионов: предпочитаем валидные значения (не NULL/пусто/дефис)
        COALESCE(
            MAX(CASE WHEN "Регион затрат" IS NOT NULL AND TRIM("Регион затрат") NOT IN ('', '-') THEN "Регион затрат" END),
            ANY_VALUE("Регион затрат")
        ) AS cost_region,
        COALESCE(
            MAX(CASE WHEN "Филиал затрат" IS NOT NULL AND TRIM("Филиал затрат") NOT IN ('', '-') THEN "Филиал затрат" END),
            ANY_VALUE("Филиал затрат")
        ) AS cost_branch,
        COALESCE(
            MAX(CASE WHEN "Регион выручки" IS NOT NULL AND TRIM("Регион выручки") NOT IN ('', '-') THEN "Регион выручки" END),
            ANY_VALUE("Регион выручки")
        ) AS revenue_region,
        COALESCE(
            MAX(CASE WHEN "Филиал выручки" IS NOT NULL AND TRIM("Филиал выручки") NOT IN ('', '-') THEN "Филиал выручки" END),
            ANY_VALUE("Филиал выручки")
        ) AS revenue_branch,
        ANY_VALUE("Тип Сервиса") AS service_type,
        ANY_VALUE("Тип ресурса") AS resource_type,
        ANY_VALUE("Поставщик (наименование НФС)") AS supplier_name,
        AVG("Стоимость аренды 1C") AS rent_avg,
        MAX("Стоимость аренды 1C") AS rent_max,
        SUM("Выручка") AS total_revenue,
        SUM("Затраты") AS total_cost,
        -- КРИТИЧНО: Пересчитываем маржу как Revenue - Cost
        (SUM("Выручка") - SUM("Затраты")) AS total_margin,
        LEAST(200.0, GREATEST(-200.0, AVG("Маржа %"))) AS avg_margin_pct,
        COUNT(*) AS row_count,
        COUNT(DISTINCT DATE_TRUNC('month', "date_calendar")) AS months_in_data,
        SUM(CASE WHEN ("Выручка" - "Затраты") < 0 THEN ABS("Выручка" - "Затраты") ELSE 0 END) AS loss_amount,
        BOOL_OR(("Выручка" - "Затраты") < 0) AS has_negative_margin
    FROM raw_data
    GROUP BY "Контракт", "Канал"
), channel_base_with_phantom AS (
    SELECT 
        cb.*,
        COALESCE(pa.is_phantom, FALSE) AS is_phantom,
        COALESCE(pa.phantom_severity, 0.0) AS phantom_severity,
        COALESCE(pa.phantom_months, 0) AS phantom_months_count,
        COALESCE(pa.total_months, 0) AS total_months_analyzed
    FROM channel_base cb
    LEFT JOIN phantom_aggregated pa 
        ON cb.contract = pa."Контракт" AND cb.channel = pa."Канал"
), rent_windows AS (
    SELECT
        cb.*,
        quantile_cont(rent_avg, 0.5) OVER (PARTITION BY cost_branch, service_type) AS rent_group_median,
        quantile_cont(rent_avg, 0.75) OVER (PARTITION BY cost_branch, service_type) AS rent_group_q3,
        quantile_cont(rent_avg, 0.25) OVER (PARTITION BY cost_branch, service_type) AS rent_group_q1
    FROM channel_base_with_phantom cb
)
SELECT
    *,
    (rent_group_q3 - rent_group_q1) AS rent_group_iqr,
    (rent_group_q3 + (rent_group_q3 - rent_group_q1) * 1.5) AS rent_group_upper,
    CASE
        WHEN rent_group_q3 IS NULL OR rent_group_q1 IS NULL THEN FALSE
        WHEN rent_avg > (rent_group_q3 + (rent_group_q3 - rent_group_q1) * 1.5) THEN TRUE
        ELSE FALSE
    END AS rent_anomaly_flag,
    GREATEST(rent_avg - COALESCE(rent_group_median, rent_avg), 0) AS rent_savings_month,
    GREATEST(rent_avg - COALESCE(rent_group_median, rent_avg), 0) * 12 AS rent_savings_year,
    CASE
        WHEN rent_group_median IS NULL OR rent_group_median = 0 THEN NULL
        ELSE rent_avg / rent_group_median
    END AS rent_deviation_ratio,
    -- Межрегиональность: оба региона валидны (не NULL/пусто/дефис) И различны
    CASE
        WHEN cost_region IS NOT NULL AND revenue_region IS NOT NULL
            AND TRIM(cost_region) != '' AND TRIM(revenue_region) != ''
            AND TRIM(cost_region) != '-' AND TRIM(revenue_region) != '-'
            AND cost_region != revenue_region
        THEN TRUE
        ELSE FALSE
    END AS is_interregional,
    -- Межфилиальность: оба филиала валидны (не NULL/пусто/дефис) И различны
    CASE
        WHEN cost_branch IS NOT NULL AND revenue_branch IS NOT NULL
            AND TRIM(cost_branch) != '' AND TRIM(revenue_branch) != ''
            AND TRIM(cost_branch) != '-' AND TRIM(revenue_branch) != '-'
            AND cost_branch != revenue_branch
        THEN TRUE
        ELSE FALSE
    END AS is_interbranch
FROM rent_windows;

-- ============================================================================
-- ФАНТОМНЫЕ КАНАЛЫ (Phantom Channels) - LTM-based
-- ============================================================================

-- Список фантомных каналов с метриками severity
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
    phantom_severity,
    phantom_months_count,
    total_months_analyzed
FROM v_channels_enriched
WHERE is_phantom
ORDER BY total_cost DESC;

-- Агрегированная статистика по фантомным каналам
CREATE OR REPLACE VIEW v_phantom_stats AS
SELECT 
    COUNT(*) as phantom_count,
    COUNT(DISTINCT contract) as phantom_contracts,
    SUM(total_cost) as total_loss,
    AVG(total_cost) as avg_loss,
    MIN(total_cost) as min_loss,
    MAX(total_cost) as max_loss,
    AVG(phantom_severity) as avg_phantom_severity,
    AVG(phantom_months_count) as avg_phantom_months
FROM v_channels_enriched
WHERE is_phantom;

-- Фантомные каналы по регионам
CREATE OR REPLACE VIEW v_phantom_by_region AS
SELECT 
    cost_region,
    cost_branch,
    COUNT(*) as phantom_count,
    SUM(total_cost) as total_loss,
    AVG(phantom_severity) as avg_severity
FROM v_channels_enriched
WHERE is_phantom
GROUP BY cost_region, cost_branch
ORDER BY total_loss DESC;
