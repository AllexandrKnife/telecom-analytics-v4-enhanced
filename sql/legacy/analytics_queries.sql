-- ============================================================================
-- SQL ЗАПРОСЫ ДЛЯ АНАЛИТИКИ ТЕЛЕКОМ ДАННЫХ
-- ============================================================================
-- Проект: PandasAI_Project_v4_SQL
-- Назначение: Переиспользуемые SQL запросы для DuckDB
-- Дата создания: 2026-01-16
-- ============================================================================

-- ============================================================================
-- 1. ОБЩАЯ СТАТИСТИКА
-- ============================================================================

-- 1.1. Базовая статистика по данным
CREATE OR REPLACE VIEW v_basic_stats AS
SELECT 
    COUNT(*) as total_rows,
    COUNT(DISTINCT "Контракт") as unique_contracts,
    COUNT(DISTINCT "Канал") as unique_channels,
    COUNT(DISTINCT "Наименование клиента") as unique_clients,
    MIN("date_calendar") as date_from,
    MAX("date_calendar") as date_to,
    SUM("Выручка") as total_revenue,
    SUM("Затраты") as total_cost,
    SUM("Маржа") as total_margin,
    LEAST(200.0, GREATEST(-200.0, AVG("Маржа %"))) as avg_margin_pct
FROM raw_data;

-- 1.2. Статистика по сегментам
CREATE OR REPLACE VIEW v_stats_by_segment AS
SELECT 
    "Сегмент" as segment,
    COUNT(*) as row_count,
    COUNT(DISTINCT "Контракт") as contracts,
    SUM("Выручка") as revenue,
    SUM("Затраты") as cost,
    SUM("Маржа") as margin,
    LEAST(200.0, GREATEST(-200.0, AVG("Маржа %"))) as avg_margin_pct
FROM raw_data
GROUP BY "Сегмент"
ORDER BY margin ASC;

-- ============================================================================
-- 2. АНОМАЛЬНЫЕ КОНТРАКТЫ
-- ============================================================================

-- 3.1. Убыточные контракты (маржа < 0)
CREATE OR REPLACE VIEW v_loss_contracts AS
SELECT 
    "Контракт" as contract,
    "Наименование клиента" as client,
    "Сегмент" as segment,
    COUNT(*) as channel_count,
    SUM("Выручка") as total_revenue,
    SUM("Затраты") as total_cost,
    SUM("Маржа") as total_margin,
    LEAST(200.0, GREATEST(-200.0, AVG("Маржа %"))) as avg_margin_pct,
    MIN("date_calendar") as date_from,
    MAX("date_calendar") as date_to
FROM raw_data
GROUP BY "Контракт", "Наименование клиента", "Сегмент"
HAVING SUM("Маржа") < 0
ORDER BY total_margin ASC;

-- 3.2. Контракты с критически низкой маржой (< -50%)
CREATE OR REPLACE VIEW v_critical_margin_contracts AS
SELECT 
    "Контракт" as contract,
    "Наименование клиента" as client,
    "Сегмент" as segment,
    SUM("Выручка") as total_revenue,
    SUM("Затраты") as total_cost,
    SUM("Маржа") as total_margin,
    LEAST(200.0, GREATEST(-200.0, AVG("Маржа %"))) as avg_margin_pct
FROM raw_data
GROUP BY "Контракт", "Наименование клиента", "Сегмент"
HAVING LEAST(200.0, GREATEST(-200.0, AVG("Маржа %"))) < -50
ORDER BY avg_margin_pct ASC;

-- 3.3. Контракты с нулевой выручкой
CREATE OR REPLACE VIEW v_zero_revenue_contracts AS
SELECT 
    "Контракт" as contract,
    "Наименование клиента" as client,
    "Сегмент" as segment,
    COUNT(*) as channel_count,
    SUM("Затраты") as total_cost
FROM raw_data
GROUP BY "Контракт", "Наименование клиента", "Сегмент"
HAVING SUM("Выручка") = 0
ORDER BY total_cost DESC;

-- ============================================================================
-- 4. МЕЖРЕГИОНАЛЬНЫЕ КОНТРАКТЫ
-- ============================================================================

-- 4.1. Контракты с разными регионами затрат и выручки
CREATE OR REPLACE VIEW v_interregional_contracts AS
SELECT 
    "Контракт" as contract,
    "Наименование клиента" as client,
    "Регион затрат" as cost_region,
    "Филиал затрат" as cost_branch,
    "Регион выручки" as revenue_region,
    "Филиал выручки" as revenue_branch,
    SUM("Выручка") as total_revenue,
    SUM("Затраты") as total_cost,
    SUM("Маржа") as total_margin
FROM raw_data
WHERE "Регион затрат" != "Регион выручки"
GROUP BY 
    "Контракт", 
    "Наименование клиента",
    "Регион затрат",
    "Филиал затрат",
    "Регион выручки",
    "Филиал выручки"
ORDER BY total_margin ASC;

-- 4.2. Убыточные межрегиональные контракты
CREATE OR REPLACE VIEW v_interregional_loss AS
SELECT 
    "Контракт" as contract,
    "Наименование клиента" as client,
    "Регион затрат" as cost_region,
    "Филиал затрат" as cost_branch,
    "Регион выручки" as revenue_region,
    "Филиал выручки" as revenue_branch,
    SUM("Выручка") as total_revenue,
    SUM("Затраты") as total_cost,
    SUM("Маржа") as total_margin,
    LEAST(200.0, GREATEST(-200.0, AVG("Маржа %"))) as avg_margin_pct
FROM raw_data
WHERE "Регион затрат" != "Регион выручки"
GROUP BY 
    "Контракт", 
    "Наименование клиента",
    "Регион затрат",
    "Филиал затрат",
    "Регион выручки",
    "Филиал выручки"
HAVING SUM("Маржа") < 0
ORDER BY total_margin ASC;

-- ============================================================================
-- 5. АНОМАЛЬНЫЕ КАНАЛЫ
-- ============================================================================

-- 5.1. Каналы с отрицательной маржой
CREATE OR REPLACE VIEW v_negative_margin_channels AS
SELECT 
    "date_calendar",
    "Контракт" as contract,
    "Канал" as channel,
    "Наименование клиента" as client,
    "Тип Сервиса" as service_type,
    "Выручка" as revenue,
    "Затраты" as cost,
    "Маржа" as margin,
    "Маржа %" as margin_pct,
    "Регион затрат" as cost_region
FROM raw_data
WHERE "Маржа" < 0
ORDER BY "Маржа" ASC;

-- 5.2. Топ-50 каналов по убыткам
CREATE OR REPLACE VIEW v_top_loss_channels AS
SELECT 
    "date_calendar",
    "Контракт" as contract,
    "Канал" as channel,
    "Наименование клиента" as client,
    "Тип Сервиса" as service_type,
    "Выручка" as revenue,
    "Затраты" as cost,
    "Маржа" as margin,
    "Маржа %" as margin_pct
FROM raw_data
WHERE "Маржа" < 0
ORDER BY "Маржа" ASC
LIMIT 50;

-- ============================================================================
-- 6. КАЧЕСТВО ДАННЫХ
-- ============================================================================

-- 6.1. Проверка на дубликаты
CREATE OR REPLACE VIEW v_duplicates AS
SELECT 
    "Контракт",
    "Канал",
    "date_calendar",
    "Наименование клиента",
    COUNT(*) as duplicate_count,
    SUM("Выручка") as total_revenue,
    SUM("Затраты") as total_cost
FROM raw_data
GROUP BY "Контракт", "Канал", "date_calendar", "Наименование клиента"
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC;

-- 6.2. Проверка на пропущенные значения
CREATE OR REPLACE VIEW v_missing_values AS
SELECT 
    'Поставщик (наименование НФС)' as column_name,
    COUNT(*) as missing_count
FROM raw_data
WHERE "Поставщик (наименование НФС)" IS NULL
UNION ALL
SELECT 
    'Регион затрат' as column_name,
    COUNT(*) as missing_count
FROM raw_data
WHERE "Регион затрат" IS NULL
UNION ALL
SELECT 
    'Филиал затрат' as column_name,
    COUNT(*) as missing_count
FROM raw_data
WHERE "Филиал затрат" IS NULL;

-- ============================================================================
-- 7. ВРЕМЕННЫЕ ТРЕНДЫ
-- ============================================================================

-- 7.1. Динамика по месяцам
CREATE OR REPLACE VIEW v_monthly_trends AS
SELECT 
    DATE_TRUNC('month', "date_calendar") as month,
    COUNT(*) as row_count,
    COUNT(DISTINCT "Контракт") as contracts,
    SUM("Выручка") as revenue,
    SUM("Затраты") as cost,
    SUM("Маржа") as margin,
    LEAST(200.0, GREATEST(-200.0, AVG("Маржа %"))) as avg_margin_pct
FROM raw_data
GROUP BY DATE_TRUNC('month', "date_calendar")
ORDER BY month;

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
            ANY_VALUE("Регион затрат") FILTER (WHERE "Регион затрат" IS NOT NULL AND TRIM("Регион затрат") NOT IN ('', '-')),
            ANY_VALUE("Регион затрат")
        ) AS cost_region,
        COALESCE(
            ANY_VALUE("Филиал затрат") FILTER (WHERE "Филиал затрат" IS NOT NULL AND TRIM("Филиал затрат") NOT IN ('', '-')),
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
    -- Межрегиональность: оба региона валидны (не NULL/пусто/дефис) И различны (с учётом регистра)
    CASE
        WHEN cost_region IS NOT NULL AND revenue_region IS NOT NULL
            AND TRIM(cost_region) NOT IN ('', '-', '--', 'Н/Д', 'N/A')
            AND TRIM(revenue_region) NOT IN ('', '-', '--', 'Н/Д', 'N/A')
            AND UPPER(TRIM(cost_region)) != UPPER(TRIM(revenue_region))
        THEN TRUE
        ELSE FALSE
    END AS is_interregional,
    -- Межфилиальность: оба филиала валидны (не NULL/пусто/дефис) И различны (с учётом регистра)
    CASE
        WHEN cost_branch IS NOT NULL AND revenue_branch IS NOT NULL
            AND TRIM(cost_branch) NOT IN ('', '-', '--', 'Н/Д', 'N/A')
            AND TRIM(revenue_branch) NOT IN ('', '-', '--', 'Н/Д', 'N/A')
            AND UPPER(TRIM(cost_branch)) != UPPER(TRIM(revenue_branch))
        THEN TRUE
        ELSE FALSE
    END AS is_interbranch
FROM rent_windows;

CREATE OR REPLACE VIEW v_contracts_summary AS
WITH contract_base AS (
    SELECT
        "Контракт" AS contract,
        ANY_VALUE("Наименование клиента") AS client,
        ANY_VALUE("Сегмент") AS segment,
        ANY_VALUE("ФИО Sales Manage") AS manager_name,
        -- Приоритетный выбор регионов: предпочитаем валидные значения (не NULL/пусто/дефис)
        COALESCE(
            ANY_VALUE("Регион затрат") FILTER (WHERE "Регион затрат" IS NOT NULL AND TRIM("Регион затрат") NOT IN ('', '-')),
            ANY_VALUE("Регион затрат")
        ) AS cost_region,
        COALESCE(
            ANY_VALUE("Филиал затрат") FILTER (WHERE "Филиал затрат" IS NOT NULL AND TRIM("Филиал затрат") NOT IN ('', '-')),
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
        SUM("Выручка") AS total_revenue,
        SUM("Затраты") AS total_cost,
        -- КРИТИЧНО: Пересчитываем маржу как Revenue - Cost
        (SUM("Выручка") - SUM("Затраты")) AS total_margin,
        LEAST(200.0, GREATEST(-200.0, AVG("Маржа %"))) AS avg_margin_pct,
        COUNT(DISTINCT "Канал") AS channel_count,
        COUNT(DISTINCT DATE_TRUNC('month', "date_calendar")) AS active_months,
        BOOL_OR(("Выручка" - "Затраты") < 0) AS has_negative_margin,
        -- ИСПРАВЛЕНО: Проверяем есть ли каналы с нулевой суммарной выручкой за LTM
        -- (это будет проверено на уровне каналов в channel_base)
        FALSE AS has_phantom  -- Заглушка, реальная проверка в channel_base
    FROM raw_data
    GROUP BY "Контракт"
), channel_summary AS (
    SELECT
        contract,
        SUM(CASE WHEN has_negative_margin THEN 1 ELSE 0 END) AS loss_channels,
        SUM(CASE WHEN has_negative_margin THEN 0 ELSE 1 END) AS profit_channels,
        SUM(CASE WHEN rent_anomaly_flag THEN 1 ELSE 0 END) AS rent_anomaly_channels,
        SUM(CASE WHEN rent_anomaly_flag THEN rent_savings_year ELSE 0 END) AS rent_savings_year,
        SUM(CASE WHEN has_negative_margin AND NOT rent_anomaly_flag THEN 1 ELSE 0 END) AS other_anomaly_channels,
        -- Для листа 04: количество УБЫТОЧНЫХ межрегиональных и межфилиальных каналов
        SUM(CASE WHEN has_negative_margin AND is_interregional THEN 1 ELSE 0 END) AS interregional_count,
        SUM(CASE WHEN has_negative_margin AND is_interbranch THEN 1 ELSE 0 END) AS interbranch_count,
        -- Суммарный убыток по убыточным каналам
        SUM(CASE WHEN has_negative_margin THEN ABS(total_margin) ELSE 0 END) AS total_loss
    FROM v_channels_enriched
    GROUP BY contract
)
SELECT
    cb.contract,
    cb.client,
    cb.segment,
    cb.manager_name,
    cb.cost_region,
    cb.cost_branch,
    cb.revenue_region,
    cb.revenue_branch,
    cb.total_revenue,
    cb.total_cost,
    cb.total_margin,
    cb.avg_margin_pct,
    cb.channel_count,
    cb.active_months,
    -- Межрегиональность: оба региона валидны И различны (с учётом регистра)
    CASE
        WHEN cb.cost_region IS NOT NULL AND cb.revenue_region IS NOT NULL
            AND TRIM(cb.cost_region) NOT IN ('', '-', '--', 'Н/Д', 'N/A')
            AND TRIM(cb.revenue_region) NOT IN ('', '-', '--', 'Н/Д', 'N/A')
            AND UPPER(TRIM(cb.cost_region)) != UPPER(TRIM(cb.revenue_region))
        THEN TRUE
        ELSE FALSE
    END AS is_interregional,
    -- Межфилиальность: оба филиала валидны И различны (с учётом регистра)
    CASE
        WHEN cb.cost_branch IS NOT NULL AND cb.revenue_branch IS NOT NULL
            AND TRIM(cb.cost_branch) NOT IN ('', '-', '--', 'Н/Д', 'N/A')
            AND TRIM(cb.revenue_branch) NOT IN ('', '-', '--', 'Н/Д', 'N/A')
            AND UPPER(TRIM(cb.cost_branch)) != UPPER(TRIM(cb.revenue_branch))
        THEN TRUE
        ELSE FALSE
    END AS is_interbranch,
    cb.has_negative_margin,
    cb.has_phantom,
    cs.loss_channels AS negative_channels,
    COALESCE(cs.profit_channels, 0) AS positive_channels,
    COALESCE(cs.rent_anomaly_channels, 0) AS rent_anomaly_channels,
    COALESCE(cs.other_anomaly_channels, 0) AS other_anomaly_channels,
    COALESCE(cs.rent_savings_year, 0) AS rent_savings_year,
    -- Для листа 04: межрегиональные/межфилиальные каналы и суммарный убыток
    COALESCE(cs.interregional_count, 0) AS interregional_count,
    COALESCE(cs.interbranch_count, 0) AS interbranch_count,
    COALESCE(cs.total_loss, 0) AS total_loss,
    -- ИСПРАВЛЕНО: Формируем причину аномалии как в v3 (с приоритетами и деталями)
    CASE
        -- Приоритет 1: Убыточные контракты (маржа < 0) с арендными аномалиями
        WHEN cb.avg_margin_pct < 0 AND COALESCE(cs.rent_anomaly_channels, 0) > 0 
            THEN 'Убыточный контракт (маржа ' || ROUND(cb.avg_margin_pct, 1) || '%); ' || 
                 cs.rent_anomaly_channels || ' канал(ов) с завышенной арендой. ■ ПРИОРИТЕТ: Требуется детальная проверка'
        -- Приоритет 2: Убыточные контракты (маржа < 0) без арендных аномалий
        WHEN cb.avg_margin_pct < 0 
            THEN 'Убыточный контракт (маржа ' || ROUND(cb.avg_margin_pct, 1) || '%). ■ ПРИОРИТЕТ: Требуется детальная проверка'
        -- Приоритет 3: Высокий процент каналов с арендными аномалиями
        WHEN COALESCE(cs.rent_anomaly_channels, 0) > 0 AND cb.channel_count > 0 
             AND (CAST(cs.rent_anomaly_channels AS FLOAT) / cb.channel_count) >= 0.3
            THEN CAST(cs.rent_anomaly_channels AS VARCHAR) || ' из ' || CAST(cb.channel_count AS VARCHAR) || 
                 ' каналов (' || ROUND((CAST(cs.rent_anomaly_channels AS FLOAT) / cb.channel_count) * 100, 0) || 
                 '%) с подозрительно высокой арендой. ■ ПРИОРИТЕТ: Требуется детальная проверка'
        -- Приоритет 4: Низкая маржа с арендными аномалиями
        WHEN cb.avg_margin_pct < 10 AND COALESCE(cs.rent_anomaly_channels, 0) > 0
            THEN 'Низкая маржа (' || ROUND(cb.avg_margin_pct, 1) || '%); ' || 
                 cs.rent_anomaly_channels || ' канал(ов) с завышенной арендой. ● Рекомендуется анализ структуры затрат'
        -- Приоритет 5: Просто арендные аномалии
        WHEN COALESCE(cs.rent_anomaly_channels, 0) > 0
            THEN cs.rent_anomaly_channels || ' канал(ов) с завышенной арендой. ● Рекомендуется анализ структуры затрат'
        -- Приоритет 6: Низкая маржа без арендных аномалий
        WHEN cb.avg_margin_pct < 10
            THEN 'Низкая маржа (' || ROUND(cb.avg_margin_pct, 1) || '%). ● Рекомендуется анализ структуры затрат'
        -- По умолчанию: нетипичное сочетание (для ML-детекции)
        ELSE 'Нетипичное сочетание выручки, затрат и количества каналов. ▲ Для справки (возможна уникальная бизнес-модель)'
    END AS anomaly_reason,
    -- ИСПРАВЛЕНО: ML score будет добавлен из Python (anomaly_detection.py)
    -- Здесь оставляем NULL, чтобы merge в excel_reporter.py работал корректно
    NULL AS contract_ml_score,
    -- ИСПРАВЛЕНО: Стратегический контракт = KEY или сегмент начинается с G (глобальные)
    CASE
        WHEN cb.segment = 'KEY' OR cb.segment LIKE 'G%' THEN 1
        ELSE 0
    END AS is_strategic,
    CASE
        WHEN cb.total_margin < 0 THEN 'Убыточный'
        WHEN cb.avg_margin_pct < 10 THEN 'Низкомаржинальный'
        ELSE 'Прибыльный'
    END AS contract_status
FROM contract_base cb
LEFT JOIN channel_summary cs ON cb.contract = cs.contract;

-- ИСПРАВЛЕНО: Показываем контракты с любой аномалией (не только убыточные)
CREATE OR REPLACE VIEW v_anomalous_contracts AS
SELECT *
FROM v_contracts_summary
WHERE has_negative_margin  -- Убыточные
   OR avg_margin_pct < 10  -- Низкомаржинальные
   OR COALESCE(rent_anomaly_channels, 0) > 0;  -- С арендными аномалиями

CREATE OR REPLACE VIEW v_contract_channels_detail AS
WITH channel_data AS (
    SELECT
        contract,
        channel,
        client,
        segment,
        manager_name,
        cost_region,
        cost_branch,
        revenue_region,
        revenue_branch,
        service_type,
        resource_type,
        supplier_name,
        row_count,
        months_in_data,
        total_revenue,
        total_cost,
        total_margin,
        LEAST(200.0, GREATEST(-200.0, avg_margin_pct)) AS avg_margin_pct,
        loss_amount,
        rent_avg,
        rent_max,
        rent_group_median,
        rent_group_q1,
        rent_group_q3,
        rent_group_iqr,
        rent_group_upper,
        rent_deviation_ratio,
        rent_savings_month,
        rent_savings_year,
        has_negative_margin AS is_negative_margin,
        is_phantom,
        is_interregional,
        is_interbranch,
        rent_anomaly_flag,
        CASE
            WHEN rent_anomaly_flag THEN 'Аренда выше медианы'
            WHEN has_negative_margin THEN 'Отрицательная маржа'
            ELSE NULL
        END AS anomaly_reason,
        -- ИСПРАВЛЕНО: Добавлена колонка для листа 02
        CASE
            WHEN is_phantom THEN 'Фантомный канал (выручка = 0)'
            WHEN has_negative_margin AND rent_anomaly_flag THEN 'Убыточный канал с завышенной арендой'
            WHEN has_negative_margin THEN 'Убыточный канал'
            WHEN rent_anomaly_flag THEN 'Завышенная аренда'
            ELSE 'Нормальный канал'
        END AS channel_anomaly_reason,
        -- ИСПРАВЛЕНО: Добавлен флаг стратегический для листа 05
        CASE WHEN segment = 'KEY' OR segment LIKE 'G%' THEN 1 ELSE 0 END AS is_strategic
    FROM v_channels_enriched
), contract_totals AS (
    SELECT
        contract,
        SUM(total_revenue) AS contract_total_revenue
    FROM v_channels_enriched
    GROUP BY contract
)
SELECT
    cd.contract,
    cd.channel,
    cd.client,
    cd.segment,
    cd.manager_name,
    cd.cost_region,
    cd.cost_branch,
    cd.revenue_region,
    cd.revenue_branch,
    cd.service_type,
    cd.resource_type,
    cd.supplier_name,
    cd.row_count,
    cd.months_in_data,
    cd.total_revenue AS channel_revenue,
    cd.total_cost,
    cd.total_margin,
    LEAST(200.0, GREATEST(-200.0, cd.avg_margin_pct)) AS avg_margin_pct,
    cd.loss_amount,
    cd.rent_avg,
    cd.rent_max,
    cd.rent_group_median,
    cd.rent_group_q1,
    cd.rent_group_q3,
    cd.rent_group_iqr,
    cd.rent_group_upper,
    cd.rent_deviation_ratio,
    cd.rent_savings_month,
    cd.rent_savings_year,
    cd.is_negative_margin,
    cd.is_phantom,
    cd.is_interregional,
    cd.rent_anomaly_flag,
    cd.anomaly_reason,
    cd.channel_anomaly_reason,  -- ИСПРАВЛЕНО: добавлена причина аномалии канала
    cd.is_strategic,  -- ИСПРАВЛЕНО: добавлен флаг стратегический
    cd.is_interbranch,  -- ИСПРАВЛЕНО: добавлен флаг
    ct.contract_total_revenue,
    CASE WHEN ct.contract_total_revenue > 0 THEN (cd.total_revenue / ct.contract_total_revenue) * 100 ELSE 0 END AS channel_revenue_share
FROM channel_data cd
LEFT JOIN contract_totals ct ON cd.contract = ct.contract;

CREATE OR REPLACE VIEW v_anomalous_channels AS
SELECT *
FROM v_contract_channels_detail
WHERE rent_anomaly_flag
   OR is_negative_margin
   OR is_phantom
   OR is_interregional
   OR avg_margin_pct < 5;

-- ============================================================================
-- ФАНТОМНЫЕ КАНАЛЫ (Phantom Channels)
-- ============================================================================
-- ИСПРАВЛЕНО: Используем агрегированные данные из v_channels_enriched
-- Фантомный канал = суммарная выручка за LTM == 0

-- Список фантомных каналов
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
    manager_name as sales_manager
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
    MAX(total_cost) as max_loss
FROM v_channels_enriched
WHERE is_phantom;

-- Фантомные каналы по регионам
CREATE OR REPLACE VIEW v_phantom_by_region AS
SELECT 
    cost_region,
    cost_branch,
    COUNT(*) as phantom_count,
    SUM(total_cost) as total_loss
FROM v_channels_enriched
WHERE is_phantom
GROUP BY cost_region, cost_branch
ORDER BY total_loss DESC;

-- ============================================================================
-- ВАЛИДАЦИЯ КАЧЕСТВА ДАННЫХ
-- ============================================================================

CREATE OR REPLACE VIEW v_quality_metrics AS
WITH base AS (
    SELECT
        SUM(CASE WHEN "is_zero_выручка" THEN 1 ELSE 0 END)    AS revenue_zero,
        SUM(CASE WHEN "is_missing_выручка" THEN 1 ELSE 0 END) AS revenue_missing,
        SUM(CASE WHEN "is_zero_затраты" THEN 1 ELSE 0 END)    AS cost_zero,
        SUM(CASE WHEN "is_missing_затраты" THEN 1 ELSE 0 END) AS cost_missing,
        SUM(CASE WHEN "is_zero_маржа" THEN 1 ELSE 0 END)      AS margin_zero,
        SUM(CASE WHEN "is_missing_маржа" THEN 1 ELSE 0 END)   AS margin_missing,
        SUM(CASE WHEN "Выручка" < 0 THEN 1 ELSE 0 END)        AS negative_revenue_count,
        SUM(CASE WHEN "Затраты" < 0 THEN 1 ELSE 0 END)        AS negative_cost_count,
        SUM(CASE WHEN "Затраты" < 0 THEN "Затраты" ELSE 0 END) AS negative_cost_amount,
        SUM(CASE WHEN ABS(("Выручка" - "Затраты") - "Маржа") > 0.01 THEN 1 ELSE 0 END) AS margin_mismatch_count
    FROM raw_data
), duplicates AS (
    SELECT
        COALESCE(COUNT(*), 0) AS duplicate_groups,
        COALESCE(SUM(total_revenue), 0.0) AS duplicate_revenue
    FROM v_duplicates
), phantom AS (
    SELECT
        COALESCE(phantom_count, 0) AS phantom_count,
        COALESCE(total_loss, 0.0)  AS phantom_loss
    FROM v_phantom_stats
)
SELECT 'Нули (Выручка)' AS metric, revenue_zero AS issue_count, 0.0 AS issue_amount FROM base
UNION ALL SELECT 'Пропуски (Выручка)', revenue_missing, 0.0 FROM base
UNION ALL SELECT 'Нули (Затраты)', cost_zero, 0.0 FROM base
UNION ALL SELECT 'Пропуски (Затраты)', cost_missing, 0.0 FROM base
UNION ALL SELECT 'Нули (Маржа)', margin_zero, 0.0 FROM base
UNION ALL SELECT 'Пропуски (Маржа)', margin_missing, 0.0 FROM base
UNION ALL SELECT 'Отрицательная выручка', negative_revenue_count, 0.0 FROM base
UNION ALL SELECT 'Отрицательные затраты', negative_cost_count, negative_cost_amount FROM base
UNION ALL SELECT 'Несоответствие маржи', margin_mismatch_count, 0.0 FROM base
UNION ALL SELECT 'Дубликаты (группы)', duplicate_groups, duplicate_revenue FROM duplicates
UNION ALL SELECT 'Фантомные каналы', phantom_count, phantom_loss FROM phantom;

-- ============================================================================
-- 