"""Модуль загрузки и предобработки данных."""
from pathlib import Path
from datetime import datetime
from typing import Sequence

import polars as pl
from loguru import logger

from analysis_v2.config import business_rules as br
from analysis_v2.core.validation import validate_data_quality


def load_excel_to_polars(
    file_path: Path,
    *,
    sheet_name: str | int = 0,
    use_cache: bool = True,
) -> pl.DataFrame:
    """Загрузка Excel файла в Polars DataFrame с кешированием.
    
    Args:
        file_path: Путь к Excel файлу
        sheet_name: Название или индекс листа (default: 0 - первый лист)
        use_cache: Использовать кеш в Parquet формате
        
    Returns:
        Polars DataFrame с данными
        
    Raises:
        FileNotFoundError: Если файл не найден
        ValueError: Если файл пустой или некорректный
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Файл не найден: {file_path}")
    
    logger.info(f"Загрузка файла: {file_path.name}")
    
    # Проверка кеша
    cache_dir = Path(br.CACHE_DIR)
    cache_file = cache_dir / f"{file_path.stem}.parquet"
    
    if use_cache and cache_file.exists():
        cache_mtime = cache_file.stat().st_mtime
        source_mtime = file_path.stat().st_mtime
        
        if cache_mtime > source_mtime:
            logger.debug(f"Загрузка из кеша: {cache_file.name}")
            df = pl.read_parquet(cache_file)
            logger.info(f"Загружено из кеша: {len(df):,} строк × {len(df.columns)} колонок")
            return df
    
    # Загрузка из Excel через Pandas (Polars пока не поддерживает Excel напрямую)
    import pandas as pd
    
    logger.debug(f"Чтение Excel файла (лист: {sheet_name})...")
    df_pandas = pd.read_excel(file_path, sheet_name=sheet_name)
    
    if df_pandas.empty:
        raise ValueError(f"Файл пустой: {file_path}")
    
    # Конвертация object колонок для безопасной передачи в Polars
    logger.debug("Обработка типов данных...")
    for col in df_pandas.columns:
        if df_pandas[col].dtype == 'object':
            # Проверяем, есть ли datetime объекты
            sample = df_pandas[col].dropna().head(10)
            if len(sample) > 0:
                first_val = sample.iloc[0]
                # Если это datetime, конвертируем в datetime64
                if isinstance(first_val, (pd.Timestamp, datetime)):
                    logger.debug(f"Конвертация '{col}': object → datetime64")
                    df_pandas[col] = pd.to_datetime(df_pandas[col], errors='coerce')
                else:
                    # Иначе конвертируем в строку
                    logger.debug(f"Конвертация '{col}': object → string")
                    df_pandas[col] = df_pandas[col].astype(str).replace('nan', None)
    
    logger.debug("Конвертация Pandas → Polars...")
    df = pl.from_pandas(df_pandas)
    
    logger.info(f"Загружено: {len(df):,} строк × {len(df.columns)} колонок")
    
    # Сохранение в кеш
    if use_cache:
        cache_dir.mkdir(parents=True, exist_ok=True)
        logger.debug(f"Сохранение в кеш: {cache_file.name}")
        df.write_parquet(cache_file)
    
    return df


def standardize_columns(df: pl.DataFrame) -> pl.DataFrame:
    """Стандартизация названий колонок.
    
    Переименовывает колонки согласно COLUMN_MAPPING из business_rules.
    
    Args:
        df: Исходный DataFrame
        
    Returns:
        DataFrame с переименованными колонками
    """
    logger.debug("Стандартизация названий колонок...")
    
    # Создаём маппинг только для существующих колонок
    rename_map = {
        old: new
        for old, new in br.COLUMN_MAPPING.items()
        if old in df.columns
    }
    
    if rename_map:
        logger.debug(f"Переименование: {list(rename_map.keys())} → {list(rename_map.values())}")
        df = df.rename(rename_map)
    
    return df


def convert_margin_percent(df: pl.DataFrame) -> pl.DataFrame:
    """Конвертация маржи: умный детект формата (доли vs проценты).
    
    Алгоритм:
    1. Приводим колонку к float.
    2. Берём выборку строк, где есть Выручка и Затраты.
    3. Считаем расчетную маржу.
    4. Сравниваем: колонка похожа на доли (0.1) или на проценты (10.0)?
    5. Приводим к целевому формату (ПРОЦЕНТЫ).
    """
    if br.COL_MARGIN_PCT not in df.columns:
        return df
    
    # 1. Базовая очистка и конвертация в float
    df = df.with_columns([
        pl.col(br.COL_MARGIN_PCT)
        .cast(pl.Utf8)
        .str.replace_all("%", "")
        .str.replace_all(",", ".")
        .str.strip_chars()
        .cast(pl.Float64, strict=False)
        .alias(br.COL_MARGIN_PCT)
    ])
    
    # Если нет колонок для проверки, просто возвращаем (или используем эвристику)
    missing_cols = []
    if br.COL_REVENUE not in df.columns:
        missing_cols.append(br.COL_REVENUE)
    if br.COL_COST not in df.columns:
        missing_cols.append(br.COL_COST)
    
    if missing_cols:
        logger.warning(
            "⚠️ Не хватает колонок для сверки маржи: %s. Пропускаем умный детект. Доступные колонки: %s",
            missing_cols,
            df.columns,
        )
        return df

    try:
        # 2. Берем выборку для теста (не пустые, выручка > 1000 для стабильности)
        # Доп фильтрация: убираем строки где маржа явно 0 или null до конвертации
        # Но у нас уже float
        
        sample = (
            df.filter(
                (pl.col(br.COL_REVENUE).is_not_null()) & 
                (pl.col(br.COL_COST).is_not_null()) & 
                (pl.col(br.COL_MARGIN_PCT).is_not_null()) &
                (pl.col(br.COL_REVENUE) > 1000) &
                (pl.col(br.COL_MARGIN_PCT).abs() > 0.0001) # Исключаем нули
            )
            .sample(n=min(100, len(df)), seed=42) # До 100 строк
        )
        
        logger.info("🔎 Выборка для анализа маржи: %d строк", len(sample))
        
        if len(sample) < 5:
            logger.warning("⚠️ Слишком мало данных для сверки маржи: %d строк. Пропускаю.", len(sample))
            return df
            
        # 3. Считаем варианты
        rev = sample[br.COL_REVENUE]
        cost = sample[br.COL_COST]
        orig = sample[br.COL_MARGIN_PCT]
        
        calc_pct = (rev - cost) / rev * 100
        
        # Печатаем пример для отладки
        logger.info(
            "Пример данных:\nRev: %s\nCost: %s\nOrig Margin: %s\nCalc Margin %%: %s",
            rev[0],
            cost[0],
            orig[0],
            calc_pct[0],
        )
        
        mae_if_percent = (orig - calc_pct).abs().mean()
        mae_if_ratio = (orig * 100 - calc_pct).abs().mean()
        
        logger.info(
            "📊 Результаты анализа формата маржи: MAE_if_percent=%.4f, MAE_if_ratio=%.4f",
            mae_if_percent,
            mae_if_ratio,
        )

        if mae_if_ratio < mae_if_percent:
            logger.warning("💡 ОБНАРУЖЕНЫ ДОЛИ (0.XX)! Конвертирую в ПРОЦЕНТЫ (умножаю на 100).")
            df = df.with_columns([
                (pl.col(br.COL_MARGIN_PCT) * 100).alias(br.COL_MARGIN_PCT)
            ])
        else:
            logger.info("✅ Данные уже в ПРОЦЕНТАХ (XX.X). Оставляю как есть.")
            
    except Exception as e:
        logger.error(f"❌ Ошибка при умной конвертации маржи: {e}")
        import traceback
        logger.error(traceback.format_exc())
        
    return df


def _log_dataframe_preview(df: pl.DataFrame, stage: str) -> None:
    """Логирует колонки и несколько строк для прозрачности обработки."""
    logger.debug(f"[{stage}] Колонки: {df.columns}")
    preview = df.head(5)
    if preview.height > 0:
        logger.debug("[%s] Превью данных:\n%s", stage, preview.to_pandas().to_string(index=False))


def _normalize_flag_name(column: str) -> str:
    """Приводит имя колонки к безопасному формату для служебных флагов."""
    return (
        column.strip()
        .lower()
        .replace(" ", "_")
        .replace("/", "_")
        .replace("%", "pct")
    )


def clean_numeric_columns(df: pl.DataFrame, columns: Sequence[str]) -> pl.DataFrame:
    """Очищает и конвертирует числовые колонки в float64."""
    expressions: list[pl.Expr] = []
    for column in columns:
        if column not in df.columns:
            continue
        expressions.append(
            pl.col(column)
            .cast(pl.Utf8)
            .str.replace_all(r"\s+", "")
            .str.replace_all("\u00A0", "")
            .str.replace_all(",", ".")
            .replace("", None)
            .cast(pl.Float64, strict=False)
            .alias(column)
        )
    if expressions:
        df = df.with_columns(expressions)
    return df


def flag_zero_vs_missing(df: pl.DataFrame, columns: Sequence[str]) -> pl.DataFrame:
    """Добавляет флаги реальных нулей и пропусков для контроля качества."""
    stats = []
    expressions: list[pl.Expr] = []
    for column in columns:
        if column not in df.columns:
            continue
        zero_col = f"is_zero_{_normalize_flag_name(column)}"
        miss_col = f"is_missing_{_normalize_flag_name(column)}"
        zero_expr = ((pl.col(column) == 0) & pl.col(column).is_not_null()).alias(zero_col)
        miss_expr = pl.col(column).is_null().alias(miss_col)
        expressions.extend([zero_expr, miss_expr])
    if expressions:
        df = df.with_columns(expressions)
        for column in columns:
            zero_col = f"is_zero_{_normalize_flag_name(column)}"
            miss_col = f"is_missing_{_normalize_flag_name(column)}"
            if zero_col not in df.columns or miss_col not in df.columns:
                continue
            zero_count = int(df.select(pl.col(zero_col).sum()).item())
            miss_count = int(df.select(pl.col(miss_col).sum()).item())
            total = max(df.height, 1)
            stats.append(
                (
                    column,
                    zero_count,
                    miss_count,
                    zero_count / total * 100,
                    miss_count / total * 100,
                )
            )
    for column, zeros, missing, zero_pct, miss_pct in stats:
        if zeros or missing:
            logger.info(
                "Колонка '%s': нули=%d (%.2f%%), пропуски=%d (%.2f%%)",
                column,
                zeros,
                zero_pct,
                missing,
                miss_pct,
            )
    return df


def log_negative_revenue(df: pl.DataFrame) -> pl.DataFrame:
    """Логирует строки с отрицательной выручкой."""
    if br.COL_REVENUE in df.columns and br.REVENUE_WARNING_NEGATIVE:
        negative = df.filter(pl.col(br.COL_REVENUE) < 0)
        if negative.height > 0:
            total_negative = float(negative[br.COL_REVENUE].sum())
            # P1.3: Добавляем контекст - это корректировки, не ошибка
            logger.warning(
                "⚠️ Отрицательная выручка (корректировки): %d строк | Сумма: %,.2f руб",
                negative.height,
                total_negative,
            )
    return df


def handle_negative_costs(df: pl.DataFrame) -> pl.DataFrame:
    """Заменяет отрицательные затраты на 0 и логирует проблему."""
    if br.COL_COST not in df.columns:
        return df
    negative_mask = pl.col(br.COL_COST) < br.COST_MIN_VALID
    negative_rows = df.filter(negative_mask)
    if negative_rows.height > 0:
        total_cost = float(negative_rows[br.COL_COST].sum())
        # P1.3: Детальное логирование - это КРИТИЧЕСКАЯ ошибка данных
        logger.error(
            "❌ КРИТИЧНО: Отрицательные затраты: %d строк | "
            "Сумма: %,.2f руб | Заменяю на %.2f (потеря данных!)",
            negative_rows.height,
            total_cost,
            br.COST_REPLACE_NEGATIVE_WITH,
        )
        df = df.with_columns(
            pl.when(negative_mask)
            .then(br.COST_REPLACE_NEGATIVE_WITH)
            .otherwise(pl.col(br.COL_COST))
            .alias(br.COL_COST)
        )
    return df


def validate_margin_values(df: pl.DataFrame) -> pl.DataFrame:
    """Проверяет соответствие маржи формуле revenue - cost."""
    required = {br.COL_REVENUE, br.COL_COST, br.COL_MARGIN_RUB}
    if not required.issubset(df.columns):
        return df
    diff = (pl.col(br.COL_REVENUE) - pl.col(br.COL_COST) - pl.col(br.COL_MARGIN_RUB)).abs()
    mismatch = df.filter(diff > br.MARGIN_TOLERANCE_RUB)
    if mismatch.height > 0:
        # P1.3: Добавляем суммарное расхождение для оценки масштаба проблемы
        total_diff = float(mismatch.select(diff.alias("diff"))["diff"].sum())
        logger.error(
            "❌ Маржа не сходится: %d строк | "
            "Допуск: %.2f руб | Суммарное расхождение: %,.2f руб",
            mismatch.height,
            br.MARGIN_TOLERANCE_RUB,
            total_diff,
        )
    return df


def aggregate_duplicates(df: pl.DataFrame) -> pl.DataFrame:
    """Агрегирует дубликаты по ключу и логирует статистику."""
    missing_keys = [col for col in br.KEY_COLS_DUPLICATES if col not in df.columns]
    if missing_keys:
        logger.warning("Невозможно проверить дубликаты — отсутствуют колонки: %s", missing_keys)
        return df

    key_cols = list(br.KEY_COLS_DUPLICATES)
    counts_df = (
        df.group_by(key_cols)
        .len()
        .rename({"len": "_group_size"})
    )
    df_with_counts = df.join(counts_df, on=key_cols, how="left")
    duplicate_groups = df_with_counts.filter(pl.col("_group_size") > 1)
    
    # P1.3: Детальное логирование потери данных
    duplicate_rows = 0
    duplicates_revenue = 0.0
    duplicates_cost = 0.0
    duplicates_margin = 0.0
    
    if duplicate_groups.height > 0:
        duplicate_rows = int((duplicate_groups["_group_size"] - 1).sum())
        if br.COL_REVENUE in duplicate_groups.columns:
            duplicates_revenue = float(duplicate_groups[br.COL_REVENUE].sum())
        if br.COL_COST in duplicate_groups.columns:
            duplicates_cost = float(duplicate_groups[br.COL_COST].sum())
        if br.COL_MARGIN_RUB in duplicate_groups.columns:
            duplicates_margin = float(duplicate_groups[br.COL_MARGIN_RUB].sum())

    aggregations: list[pl.Expr] = [pl.len().alias("_group_size")]
    for column in df.columns:
        if column in br.KEY_COLS_DUPLICATES:
            continue
        if column in br.FINANCIAL_COLS:
            aggregations.append(pl.col(column).sum().alias(column))
        else:
            aggregations.append(pl.col(column).first().alias(column))

    df_grouped = df.group_by(list(br.KEY_COLS_DUPLICATES), maintain_order=True).agg(aggregations)
    if "_group_size" in df_grouped.columns:
        df_grouped = df_grouped.drop("_group_size")

    if duplicate_rows > 0:
        log_level = logger.critical if duplicates_revenue > br.DUPLICATES_LOG_THRESHOLD else logger.warning
        log_level(
            "⚠️ Обнаружены дубликаты: %d строк | "
            "Выручка: %,.2f руб | Затраты: %,.2f руб | Маржа: %,.2f руб",
            duplicate_rows,
            duplicates_revenue,
            duplicates_cost,
            duplicates_margin,
        )

    removed = df.height - df_grouped.height
    if removed > 0:
        logger.info("После агрегирования дубликатов осталось %d строк (было %d)", df_grouped.height, df.height)

    return df_grouped


def detect_phantom_channels(df: pl.DataFrame) -> pl.DataFrame:
    """Логирует фантомные каналы (LTM выручка <= tolerance, LTM затраты >= min_threshold).
    
    ВАЖНО: Основная детекция фантомных каналов выполняется в SQL VIEW (v_channels_enriched)
    с использованием LTM window functions. Эта функция служит для логирования на уровне
    сырых данных (до агрегации).
    
    Args:
        df: DataFrame с колонками выручки и затрат
        
    Returns:
        Исходный DataFrame (без изменений)
    """
    if br.COL_REVENUE not in df.columns or br.COL_COST not in df.columns:
        return df
    
    # ОБНОВЛЕНО: используем LTM константы для предварительной оценки
    # Реальная детекция с LTM window functions выполняется в SQL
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
            "👻 Фантомные каналы (предварительная оценка, LTM-based): %d строк | %d контрактов | Убыток: %,.2f руб",
            phantom_df.height,
            unique_contracts,
            loss,
        )
        logger.info(
            "ℹ️  Финальная детекция фантомных каналов выполняется в SQL VIEW с LTM window functions"
        )
    return df


def preprocess_data(df: pl.DataFrame) -> pl.DataFrame:
    """Предобработка данных: стандартизация и конвертация.
    
    Args:
        df: Исходный DataFrame
        
    Returns:
        Обработанный DataFrame
    """
    logger.info("Предобработка данных...")
    _log_dataframe_preview(df, stage="raw")

    df = standardize_columns(df)
    df = convert_margin_percent(df)
    df = clean_numeric_columns(
        df,
        columns=(br.COL_REVENUE, br.COL_COST, br.COL_MARGIN_RUB, br.COL_MARGIN_PCT),
    )
    df = flag_zero_vs_missing(df, columns=(br.COL_REVENUE, br.COL_COST, br.COL_MARGIN_RUB))
    df = log_negative_revenue(df)
    df = handle_negative_costs(df)
    df = validate_margin_values(df)
    df = aggregate_duplicates(df)
    df = detect_phantom_channels(df)

    _log_dataframe_preview(df, stage="preprocessed")
    logger.info("Предобработка завершена")
    
    return df


def load_data(
    file_path: Path | str,
    *,
    use_cache: bool = True,
    preprocess: bool = True,
    validate: bool = True,
) -> pl.DataFrame:
    """Главная функция загрузки данных.
    
    Args:
        file_path: Путь к файлу данных
        use_cache: Использовать кеш
        preprocess: Выполнить предобработку
        validate: Выполнить валидацию качества данных (P0.2)
        
    Returns:
        Загруженный и обработанный DataFrame
    """
    file_path = Path(file_path)
    
    # Загрузка
    df = load_excel_to_polars(file_path, use_cache=use_cache)
    
    # Предобработка
    if preprocess:
        df = preprocess_data(df)
    
    # Валидация качества данных (P0.2: skewness, unsupported types)
    if validate:
        df = validate_data_quality(df)
    
    return df
