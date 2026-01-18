# Лист 02: Аномалии аренды каналов

**Назначение:** Каналы с подозрительно высокой стоимостью аренды, выявленные комбинированным методом (статистика + ML).

## Источники данных

### SQL VIEW
- `v_channels_enriched` - обогащённые данные по каналам с расчётом аренды

### Python обработка
- **Статистическая детекция:** IQR (Interquartile Range) метод
- **ML-детекция:** Isolation Forest
- **Комбинированная оценка:** Severity Score (0-100)

### Код детекции
```python
# analysis_v2/ml/rent_anomaly_detection.py

def detect_rent_anomalies_statistical(df: pd.DataFrame) -> pd.DataFrame:
    """IQR метод: аренда > Q3 + 1.5*IQR"""
    for (branch, service), group in df.groupby(['cost_branch', 'service_type']):
        Q1 = group['rent_avg'].quantile(0.25)
        Q3 = group['rent_avg'].quantile(0.75)
        IQR = Q3 - Q1
        upper_bound = Q3 + 1.5 * IQR
        
        mask = (df['cost_branch'] == branch) & (df['service_type'] == service)
        df.loc[mask, 'rent_anomaly_iqr'] = (df.loc[mask, 'rent_avg'] > upper_bound).astype(int)
    
    return df

def detect_rent_anomalies_ml(df: pd.DataFrame) -> pd.DataFrame:
    """ML детекция через Isolation Forest"""
    features = ['rent_avg', 'rent_max', 'total_cost', 'channel_count']
    X = df[features].fillna(0)
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    model = IsolationForest(contamination=0.02, random_state=42)
    df['rent_ml_score'] = model.decision_function(X_scaled)
    df['rent_anomaly_ml'] = (model.predict(X_scaled) == -1).astype(int)
    
    return df

def detect_rent_anomalies_combined(df: pd.DataFrame) -> pd.DataFrame:
    """Комбинированная детекция с Severity Score"""
    df = detect_rent_anomalies_statistical(df)
    df = detect_rent_anomalies_ml(df)
    
    # Severity Score: взвешенная сумма
    df['rent_severity'] = (
        df['rent_anomaly_iqr'] * 50 +  # IQR: 50 баллов
        df['rent_anomaly_ml'] * 30 +   # ML: 30 баллов
        (df['rent_deviation_ratio'] - 1) * 20  # Отклонение от медианы: до 20 баллов
    ).clip(0, 100)
    
    return df
```

## Структура листа

### Колонки (41 колонка)

#### Идентификация (5 колонок)
1. **Контракт** (`contract`)
2. **Канал** (`channel`)
3. **Клиент** (`client`)
4. **Сегмент** (`segment`)
5. **Менеджер** (`manager_name`)

#### География (4 колонки)
6. **Регион затрат** (`cost_region`)
7. **Филиал затрат** (`cost_branch`)
8. **Регион выручки** (`revenue_region`)
9. **Филиал выручки** (`revenue_branch`)

#### Характеристики канала (3 колонки)
10. **Тип сервиса** (`service_type`)
11. **Тип ресурса** (`resource_type`)
12. **Поставщик** (`supplier_name`)

#### Статистика (2 колонки)
13. **Строк** (`row_count`) - Количество записей по каналу
14. **Месяцев** (`months_in_data`) - Количество месяцев с данными

#### Финансовые показатели (4 колонки)
15. **Выручка** (`total_revenue`)
16. **Затраты** (`total_cost`)
17. **Маржа** (`total_margin`)
18. **Маржа %** (`avg_margin_pct`)

#### Убыточность (1 колонка)
19. **Сумма убытка** (`loss_amount`) - Если канал убыточный

#### Аренда (8 колонок)
20. **Аренда (средняя)** (`rent_avg`) - Средняя стоимость аренды
21. **Аренда (макс)** (`rent_max`) - Максимальная стоимость аренды
22. **Медиана группы** (`rent_group_median`) - Медиана по филиалу+сервису
23. **Q1 группы** (`rent_group_q1`) - Первый квартиль
24. **Q3 группы** (`rent_group_q3`) - Третий квартиль
25. **IQR группы** (`rent_group_iqr`) - Межквартильный размах
26. **Верхняя граница** (`rent_group_upper`) - Q3 + 1.5*IQR
27. **Коэфф. отклонения** (`rent_deviation_ratio`) - rent_avg / медиана

#### Экономия (2 колонки)
28. **Экономия (месяц)** (`rent_savings_month`) - Потенциальная экономия в месяц
29. **Экономия (год)** (`rent_savings_year`) - Потенциальная экономия в год

#### Флаги (5 колонок)
30. **Убыточный** (`is_negative_margin`) - 1/0
31. **Фантомный** (`is_phantom`) - 1/0
32. **Межрегиональный** (`is_interregional`) - 1/0
33. **Межфилиальный** (`is_interbranch`) - 1/0
34. **Аренд. аномалия** (`rent_anomaly_flag`) - 1/0 (IQR метод)

#### Детекция аномалий (5 колонок)
35. **Причина аномалии** (`anomaly_reason`) - Краткое описание
36. **Причина аномалии канала** (`channel_anomaly_reason`) - Подробное описание
37. **Стратегический** (`is_strategic`) - 1/0
38. **IQR аномалия** (`rent_anomaly_iqr`) - 1/0
39. **ML аномалия** (`rent_anomaly_ml`) - 1/0

#### ML метрики (2 колонки)
40. **ML Score** (`rent_ml_score`) - Оценка от Isolation Forest
41. **Severity** (`rent_severity`) - Комбинированная оценка (0-100)

## SQL логика формирования

### Расчёт статистики аренды по группам
```sql
WITH rent_windows AS (
    SELECT
        cb.*,
        quantile_cont(rent_avg, 0.5) OVER (PARTITION BY cost_branch, service_type) AS rent_group_median,
        quantile_cont(rent_avg, 0.75) OVER (PARTITION BY cost_branch, service_type) AS rent_group_q3,
        quantile_cont(rent_avg, 0.25) OVER (PARTITION BY cost_branch, service_type) AS rent_group_q1
    FROM channel_base cb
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
    END AS rent_deviation_ratio
FROM rent_windows;
```

### Формирование причины аномалии канала
```sql
CASE
    WHEN is_phantom THEN 'Фантомный канал (выручка = 0)'
    WHEN has_negative_margin AND rent_anomaly_flag THEN 'Убыточный канал с завышенной арендой'
    WHEN has_negative_margin THEN 'Убыточный канал'
    WHEN rent_anomaly_flag THEN 'Завышенная аренда'
    ELSE 'Нормальный канал'
END AS channel_anomaly_reason
```

## Фильтрация для листа

**Строгая фильтрация (для листа 02):**
```python
# Отбираются только каналы с rent_severity >= 50
filtered_df = df[
    (df['rent_severity'] >= 50) |  # Высокий Severity Score
    (df['rent_anomaly_iqr'] == 1) |  # IQR аномалия
    (df['rent_anomaly_ml'] == 1)     # ML аномалия
].copy()
```

**Результат:** ~689 аномальных каналов (из 22,073 всего)

## Форматирование

### Порядок колонок
```python
COLUMN_ORDER = [
    'Контракт', 'Канал', 'Клиент', 'Сегмент', 'Менеджер',
    'Регион затрат', 'Филиал затрат', 'Регион выручки', 'Филиал выручки',
    'Тип сервиса', 'Тип ресурса', 'Поставщик',
    'Строк', 'Месяцев',
    'Выручка', 'Затраты', 'Маржа', 'Маржа %', 'Сумма убытка',
    'Аренда (средняя)', 'Аренда (макс)', 'Медиана группы', 
    'Q1 группы', 'Q3 группы', 'IQR группы', 'Верхняя граница',
    'Коэфф. отклонения', 'Экономия (месяц)', 'Экономия (год)',
    'Убыточный', 'Фантомный', 'Межрегиональный', 'Межфилиальный', 
    'Аренд. аномалия', 'Стратегический',
    'Причина аномалии канала', 'ML Score', 'Severity'
]
```

### Числовые форматы
- **Деньги:** `# ##0.00 ₽`
- **Проценты:** `0.00%`
- **Коэффициенты:** `0.00`
- **ML Score:** `0.0000`
- **Severity:** `0` (целое число 0-100)

### Условное форматирование
1. **Severity >= 80:** Красная заливка (критично)
2. **Severity 50-79:** Оранжевая заливка (важно)
3. **Коэфф. отклонения > 2.0:** Жёлтая заливка (в 2+ раза выше медианы)
4. **Экономия (год) > 100,000:** Зелёная заливка (высокий потенциал)
5. **Стратегический = 1:** Синяя заливка (важные клиенты)

### Ширина колонок
- **Канал:** 20
- **Клиент:** 40
- **Причина аномалии канала:** 50
- **Финансовые:** 15
- **Аренда:** 15

## Бизнес-логика

### Группировка для сравнения
Каналы сравниваются внутри групп:
- **Филиал затрат** (`cost_branch`)
- **Тип сервиса** (`service_type`)

**Обоснование:** Аренда зависит от региона и типа сервиса.

### IQR метод (статистика)
```
Верхняя граница = Q3 + 1.5 * IQR
Аномалия = rent_avg > Верхняя граница
```

**Преимущества:**
- Устойчив к выбросам
- Не требует предположений о распределении
- Интерпретируемый результат

### Isolation Forest (ML)
**Признаки:**
- `rent_avg` - Средняя аренда
- `rent_max` - Максимальная аренда
- `total_cost` - Суммарные затраты
- `channel_count` - Количество каналов (для контекста)

**Преимущества:**
- Выявляет многомерные аномалии
- Учитывает взаимосвязи признаков
- Не требует меток

### Severity Score (комбинированная оценка)
```
Severity = IQR_аномалия * 50 + ML_аномалия * 30 + (отклонение_от_медианы - 1) * 20
Диапазон: [0, 100]
```

**Интерпретация:**
- **0-49:** Нормальная аренда
- **50-79:** Подозрительная аренда (требует проверки)
- **80-100:** Критическая аренда (требует немедленного действия)

### Расчёт экономии
```sql
Экономия (месяц) = MAX(0, rent_avg - rent_group_median)
Экономия (год) = Экономия (месяц) * 12
```

**Предположение:** Можно снизить аренду до медианы по группе.

## Использование

### Для аналитика
1. Отсортировать по Severity (DESC)
2. Проверить топ-50 каналов
3. Сравнить с медианой группы
4. Детализировать через поставщиков

### Для менеджера по закупкам
1. Фокус на каналах с Severity >= 80
2. Проверить контракты с поставщиками
3. Оценить потенциальную экономию
4. Приоритизировать переговоры

### Для финансового контролёра
1. Суммарная потенциальная экономия
2. Доля аномальных каналов по филиалам
3. Топ-10 поставщиков с завышенной арендой

## Примечания

- **Группировка:** Филиал + Тип сервиса (важно для корректного сравнения)
- **Медиана vs Среднее:** Используется медиана (устойчива к выбросам)
- **Комбинированный подход:** IQR + ML дают более надёжные результаты
- **Severity Score:** Позволяет приоритизировать работу
- **Стратегические клиенты:** Требуют особого подхода при переговорах
