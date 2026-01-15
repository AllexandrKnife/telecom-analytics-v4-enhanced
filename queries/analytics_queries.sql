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
    AVG("Маржа %") as avg_margin_pct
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
    AVG("Маржа %") as avg_margin_pct
FROM raw_data
GROUP BY "Сегмент"
ORDER BY margin ASC;

-- ============================================================================
-- 2. ФАНТОМНЫЕ КАНАЛЫ (Phantom Channels)
-- ============================================================================
-- Определение: Выручка == 0 AND Затраты > 0

-- 2.1. Список фантомных каналов
CREATE OR REPLACE VIEW v_phantom_channels AS
SELECT 
    "date_calendar",
    "Контракт" as contract,
    "Канал" as channel,
    "Наименование клиента" as client,
    "Сегмент" as segment,
    "Тип Сервиса" as service_type,
    "Регион затрат" as cost_region,
    "Филиал затрат" as cost_branch,
    "Затраты" as cost,
    "Маржа" as margin,
    "ФИО Sales Manage" as sales_manager
FROM raw_data
WHERE "Выручка" = 0 AND "Затраты" > 0
ORDER BY "Затраты" DESC;

-- 2.2. Агрегированная статистика по фантомным каналам
CREATE OR REPLACE VIEW v_phantom_stats AS
SELECT 
    COUNT(*) as phantom_count,
    COUNT(DISTINCT "Контракт") as phantom_contracts,
    SUM("Затраты") as total_loss,
    AVG("Затраты") as avg_loss,
    MIN("Затраты") as min_loss,
    MAX("Затраты") as max_loss
FROM raw_data
WHERE "Выручка" = 0 AND "Затраты" > 0;

-- 2.3. Фантомные каналы по регионам
CREATE OR REPLACE VIEW v_phantom_by_region AS
SELECT 
    "Регион затрат" as cost_region,
    "Филиал затрат" as cost_branch,
    COUNT(*) as phantom_count,
    SUM("Затраты") as total_loss
FROM raw_data
WHERE "Выручка" = 0 AND "Затраты" > 0
GROUP BY "Регион затрат", "Филиал затрат"
ORDER BY total_loss DESC;

-- ============================================================================
-- 3. АНОМАЛЬНЫЕ КОНТРАКТЫ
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
    AVG("Маржа %") as avg_margin_pct,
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
    AVG("Маржа %") as avg_margin_pct
FROM raw_data
GROUP BY "Контракт", "Наименование клиента", "Сегмент"
HAVING AVG("Маржа %") < -50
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
    AVG("Маржа %") as avg_margin_pct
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
    AVG("Маржа %") as avg_margin_pct
FROM raw_data
GROUP BY DATE_TRUNC('month', "date_calendar")
ORDER BY month;

-- ============================================================================
-- КОНЕЦ ФАЙЛА
-- ============================================================================
