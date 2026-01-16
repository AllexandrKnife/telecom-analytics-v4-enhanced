Модуль data loading и validation.
- Все функции возвращают Polars LazyFrame или DuckDB connection
- Обязательная валидация: zero vs null, margin >= -100%, phantom definition
- Логировать удаления через loguru с метриками revenue/cost
