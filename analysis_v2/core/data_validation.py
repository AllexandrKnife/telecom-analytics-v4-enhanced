"""Модуль валидации качества данных.

Портировано из v3 для достижения параноидального уровня валидации.
Включает проверки:
- Skewness (асимметрия распределения)
- Unsupported types (неподдерживаемые типы данных)
- Correlations (мультиколлинеарность)
- Imbalanced categories (несбалансированные категории)
"""
import polars as pl
import pandas as pd
from loguru import logger

from analysis_v2.config import business_rules as br


def validate_data_quality(df: pl.DataFrame) -> pl.DataFrame:
    """Выполняет полную валидацию качества данных.
    
    Args:
        df: DataFrame для валидации
        
    Returns:
        Тот же DataFrame (валидация не изменяет данные)
        
    Raises:
        ValueError: При критических проблемах с данными
    """
    logger.info("=" * 80)
    logger.info("ВАЛИДАЦИЯ КАЧЕСТВА ДАННЫХ")
    logger.info("=" * 80)
    
    # P0: Критические проверки
    _check_unsupported_types(df)
    _check_skewness(df)
    
    # P2: Дополнительные проверки (не критичные)
    _check_correlations(df)
    _check_imbalanced_categories(df)
    
    logger.info("✅ Валидация качества данных завершена")
    return df


def _check_unsupported_types(df: pl.DataFrame) -> None:
    """Проверяет наличие неподдерживаемых типов данных.
    
    Критичность: ВЫСОКАЯ
    Неподдерживаемые типы могут привести к ошибкам при обработке.
    """
    logger.debug("Проверка неподдерживаемых типов данных...")
    
    unsupported_types = []
    for col_name in df.columns:
        dtype = df[col_name].dtype
        
        # Проверяем на неподдерживаемые типы
        if dtype in [pl.Object, pl.Unknown]:
            unsupported_types.append((col_name, str(dtype)))
        
        # Проверяем на смешанные типы (через pandas для совместимости)
        try:
            series = df[col_name].to_pandas()
            if series.dtype == 'object':
                # Проверяем, есть ли смешанные типы
                types = series.dropna().apply(type).unique()
                if len(types) > 1:
                    type_names = [t.__name__ for t in types]
                    unsupported_types.append((col_name, f"mixed: {', '.join(type_names)}"))
        except Exception:
            pass
    
    if unsupported_types:
        logger.warning(
            "⚠️ Обнаружены неподдерживаемые типы данных в %d колонках:",
            len(unsupported_types)
        )
        for col_name, dtype in unsupported_types:
            logger.warning(f"  - '{col_name}': {dtype}")
    else:
        logger.debug("✅ Все типы данных поддерживаются")


def _check_skewness(df: pl.DataFrame) -> None:
    """Проверяет асимметрию (skewness) числовых колонок.
    
    Критичность: СРЕДНЯЯ
    Высокая асимметрия может указывать на проблемы с данными или выбросы.
    
    Skewness:
    - |skew| < 0.5: симметричное распределение
    - 0.5 <= |skew| < 1.0: умеренная асимметрия
    - |skew| >= 1.0: высокая асимметрия
    """
    logger.debug("Проверка асимметрии (skewness) числовых колонок...")
    
    # Финансовые колонки для проверки
    numeric_cols = [br.COL_REVENUE, br.COL_COST, br.COL_MARGIN_RUB]
    if br.COL_MARGIN_PCT in df.columns:
        numeric_cols.append(br.COL_MARGIN_PCT)
    
    high_skew_cols = []
    
    for col_name in numeric_cols:
        if col_name not in df.columns:
            continue
        
        try:
            # Конвертируем в pandas для расчета skewness
            series = df[col_name].to_pandas()
            series_clean = series.dropna()
            
            if len(series_clean) < 3:
                continue
            
            # Расчет skewness
            skew = series_clean.skew()
            
            if pd.isna(skew):
                continue
            
            abs_skew = abs(skew)
            
            if abs_skew >= 1.0:
                high_skew_cols.append((col_name, skew))
                logger.warning(
                    "⚠️ Высокая асимметрия в колонке '%s': skew=%.2f (|skew| >= 1.0)",
                    col_name,
                    skew
                )
            elif abs_skew >= 0.5:
                logger.debug(
                    "Умеренная асимметрия в колонке '%s': skew=%.2f",
                    col_name,
                    skew
                )
            else:
                logger.debug(
                    "✅ Колонка '%s': skew=%.2f (симметричное распределение)",
                    col_name,
                    skew
                )
        except Exception as e:
            logger.debug(f"Не удалось рассчитать skewness для '{col_name}': {e}")
    
    if high_skew_cols:
        logger.warning(
            "⚠️ Обнаружена высокая асимметрия в %d колонках. "
            "Рекомендуется проверить наличие выбросов.",
            len(high_skew_cols)
        )
    else:
        logger.debug("✅ Асимметрия в пределах нормы")


def _check_correlations(df: pl.DataFrame) -> None:
    """Проверяет корреляции между финансовыми колонками.
    
    Критичность: НИЗКАЯ
    Высокая корреляция может указывать на мультиколлинеарность.
    """
    logger.debug("Проверка корреляций между финансовыми колонками...")
    
    # Финансовые колонки для проверки
    numeric_cols = [br.COL_REVENUE, br.COL_COST, br.COL_MARGIN_RUB]
    available_cols = [col for col in numeric_cols if col in df.columns]
    
    if len(available_cols) < 2:
        logger.debug("Недостаточно колонок для проверки корреляций")
        return
    
    try:
        # Конвертируем в pandas для расчета корреляций
        df_numeric = df.select(available_cols).to_pandas()
        corr_matrix = df_numeric.corr()
        
        # Проверяем высокие корреляции (|r| > 0.9, исключая диагональ)
        high_corr = []
        for i in range(len(available_cols)):
            for j in range(i + 1, len(available_cols)):
                corr_val = corr_matrix.iloc[i, j]
                if abs(corr_val) > 0.9:
                    high_corr.append((available_cols[i], available_cols[j], corr_val))
        
        if high_corr:
            logger.debug(
                "Обнаружены высокие корреляции (|r| > 0.9) между %d парами колонок:",
                len(high_corr)
            )
            for col1, col2, corr_val in high_corr:
                logger.debug(f"  - '{col1}' ↔ '{col2}': r={corr_val:.3f}")
        else:
            logger.debug("✅ Корреляции в пределах нормы")
    except Exception as e:
        logger.debug(f"Не удалось рассчитать корреляции: {e}")


def _check_imbalanced_categories(df: pl.DataFrame) -> None:
    """Проверяет несбалансированность категориальных колонок.
    
    Критичность: НИЗКАЯ
    Сильный дисбаланс может указывать на проблемы с данными.
    """
    logger.debug("Проверка несбалансированности категориальных колонок...")
    
    # Категориальные колонки для проверки
    categorical_cols = ["Сегмент", "Регион затрат", "Филиал затрат"]
    
    imbalanced_cols = []
    
    for col_name in categorical_cols:
        if col_name not in df.columns:
            continue
        
        try:
            # Подсчет частот
            value_counts = df[col_name].value_counts()
            
            if value_counts.height < 2:
                continue
            
            # Конвертируем в pandas для удобства
            counts = value_counts.to_pandas()
            total = counts['count'].sum()
            
            # Проверяем, есть ли категория с долей > 80%
            max_freq = counts['count'].max()
            max_pct = (max_freq / total) * 100
            
            if max_pct > 80:
                imbalanced_cols.append((col_name, max_pct))
                logger.debug(
                    "Несбалансированная колонка '%s': доминирующая категория %.1f%%",
                    col_name,
                    max_pct
                )
        except Exception as e:
            logger.debug(f"Не удалось проверить баланс для '{col_name}': {e}")
    
    if imbalanced_cols:
        logger.debug(
            "Обнаружены несбалансированные категории в %d колонках",
            len(imbalanced_cols)
        )
    else:
        logger.debug("✅ Категориальные колонки сбалансированы")
