# Лист 00: Dashboard (Сводная панель)

**Назначение:** Общая сводка по всем данным и ключевым метрикам качества.

## Источники данных

### SQL VIEW
- `v_basic_stats` - базовая статистика по всем данным
- `v_stats_by_segment` - статистика по сегментам клиентов
- `v_quality_metrics` - метрики качества данных

### Python обработка
- Нет дополнительной обработки, данные берутся напрямую из VIEW

## Структура листа

### Секция 1: Базовая статистика
**Источник:** `v_basic_stats`

**Колонки:**
- `total_rows` - Всего строк в датасете
- `unique_contracts` - Уникальных контрактов
- `unique_channels` - Уникальных каналов
- `unique_clients` - Уникальных клиентов
- `date_from` - Начало периода
- `date_to` - Конец периода
- `total_revenue` - Суммарная выручка (руб)
- `total_cost` - Суммарные затраты (руб)
- `total_margin` - Суммарная маржа (руб)
- `avg_margin_pct` - Средняя маржа (%)

**SQL логика:**
```sql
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
```

### Секция 2: Статистика по сегментам
**Источник:** `v_stats_by_segment`

**Колонки:**
- `segment` - Сегмент клиента (KEY, G1, G2, B1, B2, etc.)
- `row_count` - Количество строк
- `contracts` - Количество контрактов
- `revenue` - Выручка (руб)
- `cost` - Затраты (руб)
- `margin` - Маржа (руб)
- `avg_margin_pct` - Средняя маржа (%)

**SQL логика:**
```sql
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
```

**Сортировка:** По марже (ASC) - сначала самые убыточные сегменты

### Секция 3: Метрики качества данных
**Источник:** `v_quality_metrics`

**Колонки:**
- `metric` - Название метрики
- `issue_count` - Количество проблемных записей
- `issue_amount` - Сумма (руб) для финансовых метрик

**Метрики:**
1. **Нули (Выручка)** - строки с нулевой выручкой
2. **Нули (Затраты)** - строки с нулевыми затратами
3. **Нули (Маржа)** - строки с нулевой маржой
4. **Пропуски (Выручка)** - строки с NULL выручкой
5. **Пропуски (Затраты)** - строки с NULL затратами
6. **Пропуски (Маржа)** - строки с NULL маржой
7. **Отрицательная выручка** - корректировки/возвраты
8. **Отрицательные затраты** - ошибки данных (критично!)
9. **Расхождение маржи** - маржа != выручка - затраты
10. **Дубликаты** - повторяющиеся записи
11. **Фантомные каналы** - выручка = 0, затраты > 0

**SQL логика:**
```sql
WITH base AS (
    SELECT
        SUM(CASE WHEN "is_zero_выручка" THEN 1 ELSE 0 END) AS revenue_zero,
        SUM(CASE WHEN "is_zero_затраты" THEN 1 ELSE 0 END) AS cost_zero,
        SUM(CASE WHEN "is_zero_маржа" THEN 1 ELSE 0 END) AS margin_zero,
        SUM(CASE WHEN "is_missing_выручка" THEN 1 ELSE 0 END) AS revenue_missing,
        SUM(CASE WHEN "is_missing_затраты" THEN 1 ELSE 0 END) AS cost_missing,
        SUM(CASE WHEN "is_missing_маржа" THEN 1 ELSE 0 END) AS margin_missing,
        SUM(CASE WHEN "Выручка" < 0 THEN 1 ELSE 0 END) AS revenue_negative,
        SUM(CASE WHEN "Выручка" < 0 THEN ABS("Выручка") ELSE 0 END) AS revenue_negative_amount,
        SUM(CASE WHEN "Затраты" < 0 THEN 1 ELSE 0 END) AS cost_negative,
        SUM(CASE WHEN "Затраты" < 0 THEN ABS("Затраты") ELSE 0 END) AS cost_negative_amount,
        SUM(CASE WHEN ABS("Маржа" - ("Выручка" - "Затраты")) > 0.01 THEN 1 ELSE 0 END) AS margin_mismatch,
        SUM(CASE WHEN ABS("Маржа" - ("Выручка" - "Затраты")) > 0.01 
            THEN ABS("Маржа" - ("Выручка" - "Затраты")) ELSE 0 END) AS margin_mismatch_amount
    FROM raw_data
), duplicates AS (
    SELECT COUNT(*) AS duplicate_count
    FROM v_duplicates
), phantom AS (
    SELECT
        COALESCE(phantom_count, 0) AS phantom_count,
        COALESCE(total_loss, 0.0) AS phantom_loss
    FROM v_phantom_stats
)
SELECT 'Нули (Выручка)' AS metric, revenue_zero AS issue_count, 0.0 AS issue_amount FROM base
UNION ALL SELECT 'Нули (Затраты)', cost_zero, 0.0 FROM base
UNION ALL SELECT 'Нули (Маржа)', margin_zero, 0.0 FROM base
UNION ALL SELECT 'Пропуски (Выручка)', revenue_missing, 0.0 FROM base
UNION ALL SELECT 'Пропуски (Затраты)', cost_missing, 0.0 FROM base
UNION ALL SELECT 'Пропуски (Маржа)', margin_missing, 0.0 FROM base
UNION ALL SELECT 'Отрицательная выручка', revenue_negative, revenue_negative_amount FROM base
UNION ALL SELECT 'Отрицательные затраты', cost_negative, cost_negative_amount FROM base
UNION ALL SELECT 'Расхождение маржи', margin_mismatch, margin_mismatch_amount FROM base
UNION ALL SELECT 'Дубликаты', duplicate_count, 0.0 FROM duplicates
UNION ALL SELECT 'Фантомные каналы', phantom_count, phantom_loss FROM phantom;
```

## Форматирование

### Числовые форматы
- **Целые числа:** `# ##0` (с тысячными разделителями)
- **Деньги:** `# ##0.00 ₽`
- **Проценты:** `0.00%`

### Условное форматирование
- **Отрицательные значения:** Красный цвет
- **Нулевые значения:** Серый цвет
- **Критичные метрики качества:** Жёлтая заливка (>0)

### Заголовки
- **Жирный шрифт**
- **Заливка:** Светло-серый (#D9D9D9)
- **Границы:** Все границы

### Автофильтр и Freeze Panes
- **AutoFilter:** Включён на первой строке каждой секции
- **Freeze Panes:** Первая строка + первая колонка

## Бизнес-логика

### Ограничения маржи
```python
LEAST(200.0, GREATEST(-200.0, AVG("Маржа %")))
```
- Маржа ограничена диапазоном **[-200%, +200%]**
- Защита от экстремальных выбросов

### Фантомные каналы (LTM-based)
- **Критерий:** LTM выручка ≤ 0.01 руб AND LTM затраты ≥ 1000 руб
- **Порог:** ≥ 50% месяцев фантомные
- **Детали:** См. `PHANTOM_CHANNELS_LTM_REFACTORING.md`

## Использование

### Для аналитика
1. Проверить общую картину по данным
2. Выявить проблемные сегменты (низкая маржа)
3. Оценить качество данных (метрики качества)

### Для менеджера
1. Быстрая оценка масштаба проблем
2. Приоритизация работы по сегментам
3. Контроль качества входных данных

## Примечания

- Dashboard обновляется автоматически при каждом запуске пайплайна
- Все метрики рассчитываются на основе очищенных данных (после удаления дубликатов)
- Фантомные каналы считаются по новой LTM логике (с 2026-01-18)
