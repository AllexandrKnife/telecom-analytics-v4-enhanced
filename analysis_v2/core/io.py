"""Модуль загрузки и предобработки данных."""
from pathlib import Path
from typing import Optional
from datetime import datetime

import polars as pl
from loguru import logger

from analysis_v2.config import business_rules as br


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
    
    logger.debug(f"Конвертация Pandas → Polars...")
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
    if br.COL_REVENUE not in df.columns: missing_cols.append(br.COL_REVENUE)
    if br.COL_COST not in df.columns: missing_cols.append(br.COL_COST)
    
    if missing_cols:
        logger.warning(f"⚠️ Не хватает колонок для сверки маржи: {missing_cols}. Пропускаем умный детект. Доступные колонки: {df.columns}")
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
        
        logger.info(f"🔎 Выборка для анализа маржи: {len(sample)} строк")
        
        if len(sample) < 5:
            logger.warning(f"⚠️ Слишком мало данных для сверки маржи: {len(sample)} строк. Пропускаю.")
            return df
            
        # 3. Считаем варианты
        rev = sample[br.COL_REVENUE]
        cost = sample[br.COL_COST]
        orig = sample[br.COL_MARGIN_PCT]
        
        calc_pct = (rev - cost) / rev * 100
        
        # Печатаем пример для отладки
        logger.info(f"Пример данных:\nRev: {rev[0]}\nCost: {cost[0]}\nOrig Margin: {orig[0]}\nCalc Margin %: {calc_pct[0]}")
        
        mae_if_percent = (orig - calc_pct).abs().mean()
        mae_if_ratio = (orig * 100 - calc_pct).abs().mean()
        
        logger.info(f"📊 Результаты анализа формата маржи: MAE_if_percent={mae_if_percent:.4f}, MAE_if_ratio={mae_if_ratio:.4f}")
        
        if mae_if_ratio < mae_if_percent:
            logger.warning(f"💡 ОБНАРУЖЕНЫ ДОЛИ (0.XX)! Конвертирую в ПРОЦЕНТЫ (умножаю на 100).")
            df = df.with_columns([
                (pl.col(br.COL_MARGIN_PCT) * 100).alias(br.COL_MARGIN_PCT)
            ])
        else:
            logger.info(f"✅ Данные уже в ПРОЦЕНТАХ (XX.X). Оставляю как есть.")
            
    except Exception as e:
        logger.error(f"❌ Ошибка при умной конвертации маржи: {e}")
        import traceback
        logger.error(traceback.format_exc())
        
    return df


def preprocess_data(df: pl.DataFrame) -> pl.DataFrame:
    """Предобработка данных: стандартизация и конвертация.
    
    Args:
        df: Исходный DataFrame
        
    Returns:
        Обработанный DataFrame
    """
    logger.info("Предобработка данных...")
    
    # Стандартизация колонок
    df = standardize_columns(df)
    
    # Конвертация маржи
    df = convert_margin_percent(df)
    
    logger.info("Предобработка завершена")
    
    return df


def load_data(
    file_path: Path | str,
    *,
    use_cache: bool = True,
    preprocess: bool = True,
) -> pl.DataFrame:
    """Главная функция загрузки данных.
    
    Args:
        file_path: Путь к файлу данных
        use_cache: Использовать кеш
        preprocess: Выполнить предобработку
        
    Returns:
        Загруженный и обработанный DataFrame
    """
    file_path = Path(file_path)
    
    # Загрузка
    df = load_excel_to_polars(file_path, use_cache=use_cache)
    
    # Предобработка
    if preprocess:
        df = preprocess_data(df)
    
    return df
