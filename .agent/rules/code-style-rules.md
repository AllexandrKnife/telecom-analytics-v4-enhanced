---
trigger: always_on
description: Правила стиля кода и архитектурные соглашения для проекта
---

# Правила стиля кода

## Python стиль

Когда вы пишете Python код:

1. **Type Hints обязательны**
   ```python
   def process_data(df: pl.DataFrame, threshold: float) -> pl.DataFrame:
       """Обработка данных с типизацией."""
   ```

2. **Использование pathlib**
   ```python
   from pathlib import Path
   
   # ✅ Правильно
   config_path = Path(__file__).parent / "config.json"
   
   # ❌ Неправильно
   config_path = "./config.json"
   ```

3. **Логирование через loguru**
   ```python
   from loguru import logger
   
   logger.info("Обработка {n} строк", n=len(df))
   logger.error("Критическая ошибка: {e}", e=str(error))
   ```

4. **Имена переменных**
   - Функции/переменные: `snake_case` (английский)
   - Классы: `PascalCase` (английский)
   - Константы: `UPPER_SNAKE_CASE` (английский)

## Polars использование

Когда вы работаете с Polars:

1. **Lazy API обязателен**
   ```python
   # ✅ Правильно
   df = (
       pl.scan_parquet("data.parquet")
       .filter(pl.col("revenue") > 0)
       .collect()  # Только в конце!
   )
   
   # ❌ Неправильно
   df = pl.read_parquet("data.parquet")
   df = df.filter(pl.col("revenue") > 0)
   ```

2. **Никаких циклов по строкам**
   ```python
   # ❌ ЗАПРЕЩЕНО
   for row in df.iter_rows():
       process(row)
   
   # ✅ Правильно
   df = df.with_columns(pl.col("value").map_elements(process))
   ```

3. **Оптимизация типов**
   - Используйте `Int32` вместо `Int64` где возможно
   - Используйте `String` вместо `Utf8`
   - Проверяйте `optimize_dtypes()`

## Обработка ошибок

Когда вы пишете обработку ошибок:

1. **Никогда не используйте bare except**
   ```python
   # ❌ Неправильно
   try:
       process()
   except:
       pass
   
   # ✅ Правильно
   try:
       process()
   except ValueError as e:
       logger.error("Ошибка значения: {e}", e=str(e))
       raise
   ```

2. **Логируйте все исключения**
   ```python
   try:
       result = risky_operation()
   except Exception as e:
       logger.error("Операция упала: {e}", e=str(e))
       raise
   ```

## Документация

Когда вы пишете функции:

1. **Docstring обязателен**
   ```python
   def calculate_margin(revenue: float, cost: float) -> float:
       """Расчет маржи в процентах.
       
       Args:
           revenue: Выручка в рублях
           cost: Затраты в рублях
           
       Returns:
           Маржа в процентах (10.0 = 10%)
           
       Raises:
           ValueError: Если revenue или cost отрицательные
       """
   ```

2. **Комментарии для WHY, не WHAT**
   ```python
   # ✅ Правильно
   # Используем sum() вместо mean() потому что нужна общая выручка по контракту
   total_revenue = df.group_by("contract").agg(pl.col("revenue").sum())
   
   # ❌ Неправильно
   # Суммируем выручку
   total_revenue = df.group_by("contract").agg(pl.col("revenue").sum())
   ```

## Тестирование

Когда вы пишете тесты:

1. **Каждая функция должна иметь тест**
   - Unit тесты в `tests/unit/`
   - Integration тесты в `tests/integration/`
   - Snapshot тесты в `tests/snapshots/`

2. **Тесты должны быть независимыми**
   - Не полагайтесь на порядок выполнения
   - Используйте fixtures для подготовки данных
   - Очищайте состояние после теста

3. **Покрытие кода**
   - Минимум 80% для основного кода
   - 100% для критичных функций (валидация, расчеты)