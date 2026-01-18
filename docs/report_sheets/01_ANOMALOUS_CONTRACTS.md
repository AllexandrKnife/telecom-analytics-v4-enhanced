# Лист 01: Аномальные контракты (ML-детекция)

**Назначение:** Контракты с нетипичным сочетанием выручки, затрат и количества каналов, выявленные методами машинного обучения.

## Источники данных

### SQL VIEW
- `v_contracts_summary` - агрегированная статистика по контрактам
- `contracts_with_anomalies` - результаты ML-детекции (таблица, не VIEW)

### Python обработка
- **ML-модель:** Ансамбль (Isolation Forest + Local Outlier Factor)
- **Базовые признаки:** total_revenue, total_cost, channel_count, avg_margin_pct
- **Новые признаки (v4 enhanced):**
  - `cost_revenue_ratio` - соотношение затрат к выручке
  - `phantom_channel_ratio` - доля фантомных каналов
  - `interregional_loss_ratio` - доля убытка от межрегиональных
  - `rent_to_total_cost_ratio` - доля арендных затрат
  - `channels_per_active_month` - интенсивность использования
  - `revenue_volatility` - волатильность выручки (опционально)
- **Нормализация:** StandardScaler
- **Порог аномальности:** Динамический contamination [0.05-0.15]
- **Ансамбль:** 0.7*IF + 0.3*LOF, порог ensemble_score < -0.1
- **Объяснимость:** SHAP values для топ-3 признаков
- **Приоритизация:** anomaly_priority_score (ML 40% + Убыток 30% + Стратегический 20% + Аренда 10%)
- **Кеширование:** Модели сохраняются помесячно (joblib)

### Код детекции
```python
# analysis_v2/ml/anomaly_detection.py
def detect_contract_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    features = ['total_revenue', 'total_cost', 'channel_count', 'avg_margin_pct']
    X = df[features].fillna(0)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    model = IsolationForest(contamination=0.02, random_state=42)
    df['contract_ml_score'] = model.fit_predict(X_scaled)
    df['is_contract_anomaly'] = (df['contract_ml_score'] == -1).astype(int)
    
    return df
```

## Структура листа

### Колонки (32 колонки)

#### Идентификация (4 колонки)
1. **Контракт** (`contract`) - Номер контракта
2. **Клиент** (`client`) - Наименование клиента
3. **Сегмент** (`segment`) - Сегмент клиента (KEY, G1, B1, etc.)
4. **Менеджер** (`manager_name`) - ФИО Sales Manager

#### География (4 колонки)
5. **Регион затрат** (`cost_region`)
6. **Филиал затрат** (`cost_branch`)
7. **Регион выручки** (`revenue_region`)
8. **Филиал выручки** (`revenue_branch`)

#### Финансовые показатели (4 колонки)
9. **Выручка** (`total_revenue`) - Суммарная выручка (руб)
10. **Затраты** (`total_cost`) - Суммарные затраты (руб)
11. **Маржа** (`total_margin`) - Суммарная маржа (руб)
12. **Маржа %** (`avg_margin_pct`) - Средняя маржа (%)

#### Характеристики контракта (2 колонки)
13. **Каналов** (`channel_count`) - Количество каналов
14. **Активных месяцев** (`active_months`) - Количество месяцев с данными

#### Флаги (6 колонок)
15. **Межрегиональный** (`is_interregional`) - 1/0
16. **Межфилиальный** (`is_interbranch`) - 1/0
17. **Убыточный** (`has_negative_margin`) - 1/0
18. **Фантомный** (`has_phantom`) - 1/0 (есть фантомные каналы)
19. **Стратегический** (`is_strategic`) - 1/0 (KEY или G*)
20. **Статус** (`contract_status`) - Убыточный/Низкомаржинальный/Прибыльный

#### Детализация аномалий (6 колонок)
21. **Убыточных каналов** (`negative_channels`)
22. **Прибыльных каналов** (`positive_channels`)
23. **Каналов с аренд. аномалиями** (`rent_anomaly_channels`)
24. **Прочих аномальных каналов** (`other_anomaly_channels`)
25. **Экономия аренды (год)** (`rent_savings_year`) - Потенциальная экономия (руб)
26. **Суммарный убыток** (`total_loss`) - По убыточным каналам (руб)

#### Межрегиональность (2 колонки)
27. **Межрег. каналов** (`interregional_count`) - Убыточных межрегиональных
28. **Межфил. каналов** (`interbranch_count`) - Убыточных межфилиальных

#### ML и причина (8 колонок)
29. **Причина аномалии** (`anomaly_reason`) - Текстовое описание
30. **ML Score** (`contract_ml_score`) - Оценка аномальности от Isolation Forest
31. **IF Score** (`if_score`) - Isolation Forest decision_function
32. **LOF Score** (`lof_score`) - Local Outlier Factor decision_function
33. **Ensemble Score** (`ensemble_score`) - Взвешенное среднее (0.7*IF + 0.3*LOF)
34. **Аномалия** (`is_contract_anomaly`) - 1/0 (результат ансамбля)
35. **Ранг аномалии** (`anomaly_rank`) - Позиция в рейтинге аномальности (0-100)
36. **Приоритет** (`priority_level`) - Критический/Высокий/Средний
37. **Priority Score** (`anomaly_priority_score`) - Числовая оценка приоритета
38. **Топ факторы** (`top_anomaly_factors`) - Топ-3 признака по SHAP values

## SQL логика формирования

### Базовая агрегация контрактов
```sql
WITH contract_base AS (
    SELECT
        "Контракт" AS contract,
        ANY_VALUE("Наименование клиента") AS client,
        ANY_VALUE("Сегмент") AS segment,
        ANY_VALUE("ФИО Sales Manage") AS manager_name,
        -- Приоритетный выбор регионов (не NULL/пусто/дефис)
        COALESCE(
            MAX(CASE WHEN "Регион затрат" IS NOT NULL AND TRIM("Регион затрат") NOT IN ('', '-') 
                THEN "Регион затрат" END),
            ANY_VALUE("Регион затрат")
        ) AS cost_region,
        -- Аналогично для других регионов
        SUM("Выручка") AS total_revenue,
        SUM("Затраты") AS total_cost,
        (SUM("Выручка") - SUM("Затраты")) AS total_margin,
        LEAST(200.0, GREATEST(-200.0, AVG("Маржа %"))) AS avg_margin_pct,
        COUNT(DISTINCT "Канал") AS channel_count,
        COUNT(DISTINCT DATE_TRUNC('month', "date_calendar")) AS active_months,
        BOOL_OR(("Выручка" - "Затраты") < 0) AS has_negative_margin
    FROM raw_data
    GROUP BY "Контракт"
)
```

### Агрегация каналов по контракту
```sql
channel_summary AS (
    SELECT
        contract,
        SUM(CASE WHEN has_negative_margin THEN 1 ELSE 0 END) AS loss_channels,
        SUM(CASE WHEN has_negative_margin THEN 0 ELSE 1 END) AS profit_channels,
        SUM(CASE WHEN rent_anomaly_flag THEN 1 ELSE 0 END) AS rent_anomaly_channels,
        SUM(CASE WHEN rent_anomaly_flag THEN rent_savings_year ELSE 0 END) AS rent_savings_year,
        SUM(CASE WHEN has_negative_margin AND is_interregional THEN 1 ELSE 0 END) AS interregional_count,
        SUM(CASE WHEN has_negative_margin AND is_interbranch THEN 1 ELSE 0 END) AS interbranch_count,
        SUM(CASE WHEN has_negative_margin THEN ABS(total_margin) ELSE 0 END) AS total_loss
    FROM v_channels_enriched
    GROUP BY contract
)
```

### Формирование причины аномалии
```sql
CASE
    -- Приоритет 1: Убыточные с арендными аномалиями
    WHEN avg_margin_pct < 0 AND rent_anomaly_channels > 0 
        THEN 'Убыточный контракт (маржа ' || ROUND(avg_margin_pct, 1) || '%); ' || 
             rent_anomaly_channels || ' канал(ов) с завышенной арендой. ■ ПРИОРИТЕТ: Требуется детальная проверка'
    
    -- Приоритет 2: Убыточные без арендных аномалий
    WHEN avg_margin_pct < 0 
        THEN 'Убыточный контракт (маржа ' || ROUND(avg_margin_pct, 1) || '%). ■ ПРИОРИТЕТ: Требуется детальная проверка'
    
    -- Приоритет 3: Высокий процент каналов с арендными аномалиями
    WHEN rent_anomaly_channels > 0 AND channel_count > 0 
         AND (CAST(rent_anomaly_channels AS FLOAT) / channel_count) >= 0.3
        THEN CAST(rent_anomaly_channels AS VARCHAR) || ' из ' || CAST(channel_count AS VARCHAR) || 
             ' каналов (' || ROUND((CAST(rent_anomaly_channels AS FLOAT) / channel_count) * 100, 0) || 
             '%) с подозрительно высокой арендой. ■ ПРИОРИТЕТ: Требуется детальная проверка'
    
    -- Приоритет 4: Низкая маржа с арендными аномалиями
    WHEN avg_margin_pct < 10 AND rent_anomaly_channels > 0
        THEN 'Низкая маржа (' || ROUND(avg_margin_pct, 1) || '%); ' || 
             rent_anomaly_channels || ' канал(ов) с завышенной арендой. ● Рекомендуется анализ структуры затрат'
    
    -- Приоритет 5: Просто арендные аномалии
    WHEN rent_anomaly_channels > 0
        THEN rent_anomaly_channels || ' канал(ов) с завышенной арендой. ● Рекомендуется анализ структуры затрат'
    
    -- Приоритет 6: Низкая маржа без арендных аномалий
    WHEN avg_margin_pct < 10
        THEN 'Низкая маржа (' || ROUND(avg_margin_pct, 1) || '%). ● Рекомендуется анализ структуры затрат'
    
    -- По умолчанию: нетипичное сочетание (для ML-детекции)
    ELSE 'Нетипичное сочетание выручки, затрат и количества каналов. ▲ Для справки (возможна уникальная бизнес-модель)'
END AS anomaly_reason
```

### Определение стратегического контракта
```sql
CASE
    WHEN segment = 'KEY' OR segment LIKE 'G%' THEN 1
    ELSE 0
END AS is_strategic
```

### Определение статуса контракта
```sql
CASE
    WHEN total_margin < 0 THEN 'Убыточный'
    WHEN avg_margin_pct < 10 THEN 'Низкомаржинальный'
    ELSE 'Прибыльный'
END AS contract_status
```

## Фильтрация для листа

Отбираются только контракты с `is_contract_anomaly = 1` (результат ML-детекции).

```python
# analysis_v2/core/queries.py
def get_anomalous_contracts(self) -> pd.DataFrame:
    query = """
    SELECT * FROM contracts_with_anomalies 
    WHERE is_contract_anomaly = 1
    ORDER BY contract_ml_score ASC, total_loss DESC
    """
    return self.db.query_to_pandas(query)
```

## Форматирование

### Порядок колонок
```python
COLUMN_ORDER = [
    'Контракт', 'Клиент', 'Сегмент', 'Менеджер',
    'Регион затрат', 'Филиал затрат', 'Регион выручки', 'Филиал выручки',
    'Выручка', 'Затраты', 'Маржа', 'Маржа %',
    'Каналов', 'Активных месяцев',
    'Межрегиональный', 'Межфилиальный', 'Убыточный', 'Фантомный', 'Стратегический',
    'Убыточных каналов', 'Прибыльных каналов', 
    'Каналов с аренд. аномалиями', 'Прочих аномальных каналов',
    'Экономия аренды (год)', 'Суммарный убыток',
    'Межрег. каналов', 'Межфил. каналов',
    'Причина аномалии', 'ML Score', 'Статус'
]
```

### Числовые форматы
- **Деньги:** `# ##0.00 ₽`
- **Проценты:** `0.00%`
- **Целые числа:** `# ##0`
- **ML Score:** `0.0000` (4 знака после запятой)

### Условное форматирование
1. **Маржа < 0:** Красная заливка
2. **Маржа % < 10:** Жёлтая заливка
3. **Стратегический = 1:** Зелёная заливка (важные клиенты)
4. **ML Score < -0.1:** Оранжевая заливка (сильные аномалии)

### Ширина колонок
- **Контракт:** 15
- **Клиент:** 40
- **Причина аномалии:** 80 (самая широкая)
- **Финансовые:** 15
- **Флаги:** 12

## Бизнес-логика

### Критерии аномальности

**ML-детекция (Isolation Forest):**
- Выявляет контракты с нетипичным сочетанием признаков
- Не требует меток (unsupervised learning)
- Учитывает многомерные зависимости

**Дополнительные критерии (SQL):**
- Убыточность (маржа < 0)
- Низкая маржинальность (маржа < 10%)
- Арендные аномалии (> 30% каналов с завышенной арендой)

### Приоритизация

**Символы приоритета:**
- **■ ПРИОРИТЕТ** - Требуется немедленная проверка (убыточные)
- **● Рекомендуется** - Желательна проверка (низкомаржинальные)
- **▲ Для справки** - Информационно (ML-аномалии без явных проблем)

## Использование

### Для аналитика
1. Проверить топ-10 контрактов по ML Score
2. Изучить причины аномалий
3. Детализировать через листы 02-05

### Для менеджера
1. Фокус на контрактах с символом ■ ПРИОРИТЕТ
2. Проверить стратегических клиентов (is_strategic = 1)
3. Оценить потенциальную экономию (rent_savings_year)

### Для руководителя
1. Общее количество аномальных контрактов
2. Суммарный убыток по аномальным контрактам
3. Доля стратегических клиентов среди аномальных

## Примечания

- ML-модель обучается на каждом запуске (нет сохранения модели)
- Contamination=0.02 означает ~2% самых аномальных контрактов
- Стратегические контракты (KEY, G*) требуют особого внимания
- Межрегиональность не является аномалией сама по себе, но учитывается в анализе
