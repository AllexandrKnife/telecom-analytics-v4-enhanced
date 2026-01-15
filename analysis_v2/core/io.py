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
    """Конвертация маржи из object в float.
    
    Маржинальность в % может быть в формате:
    - "10.5%" → 10.5
    - "10,5%" → 10.5
    - 10.5 → 10.5
    
    Args:
        df: DataFrame с колонкой маржи
        
    Returns:
        DataFrame с конвертированной маржей
    """
    if br.COL_MARGIN_PCT not in df.columns:
        logger.warning(f"Колонка '{br.COL_MARGIN_PCT}' не найдена, пропускаем конвертацию")
        return df
    
    logger.debug(f"Конвертация '{br.COL_MARGIN_PCT}' из object в float...")
    
    # Конвертация через Polars expressions
    df = df.with_columns([
        pl.col(br.COL_MARGIN_PCT)
        .cast(pl.Utf8)  # Сначала в строку
        .str.replace_all("%", "")  # Убираем %
        .str.replace_all(",", ".")  # Заменяем , на .
        .str.strip_chars()  # Убираем пробелы
        .cast(pl.Float64, strict=False)  # Конвертируем в float
        .alias(br.COL_MARGIN_PCT)
    ])
    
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
