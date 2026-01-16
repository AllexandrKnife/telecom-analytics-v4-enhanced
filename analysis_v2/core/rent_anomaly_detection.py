"""Статистическая детекция аномалий аренды каналов (портирование v3 → v4)."""
from typing import Optional
import pandas as pd
import numpy as np
from loguru import logger

try:
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False
    logger.warning("scikit-learn не установлен — ML-анализ аномалий каналов будет пропущен")


def _calculate_adaptive_iqr_multiplier(group_size: int, cv: float) -> float:
    """Рассчитывает адаптивный множитель IQR (аналог v3)."""
    if group_size < 10:
        base_multiplier = 1.5
    elif group_size < 50:
        base_multiplier = 2.0
    else:
        base_multiplier = 2.5
    
    if pd.notna(cv):
        if cv > 1.0:
            base_multiplier *= 1.2
        elif cv < 0.3:
            base_multiplier *= 0.9
    
    return base_multiplier


def _calculate_severity_score(
    rent: float,
    median: float,
    upper_limit: float,
    ml_score: float,
    is_iqr_anomaly: bool,
    is_ml_anomaly: bool
) -> float:
    """Рассчитывает Severity Score (0-100) — аналог v3."""
    if pd.isna(rent) or pd.isna(median) or median <= 0:
        return 0.0
    
    deviation_ratio = (rent - median) / median
    
    if deviation_ratio > 0:
        base_score = min(50.0, 50.0 * np.log1p(deviation_ratio) / np.log1p(10.0))
    else:
        base_score = 0.0
    
    iqr_bonus = 0.0
    if is_iqr_anomaly and pd.notna(upper_limit) and upper_limit > 0:
        excess_ratio = (rent - upper_limit) / upper_limit
        if excess_ratio > 0:
            iqr_bonus = min(30.0, 30.0 * np.log1p(excess_ratio) / np.log1p(5.0))
    
    ml_bonus = 0.0
    if is_ml_anomaly and pd.notna(ml_score):
        normalized_ml = max(0.0, -ml_score)
        ml_bonus = min(20.0, normalized_ml * 40.0)
    
    severity = base_score + iqr_bonus + ml_bonus
    return min(100.0, severity)


def detect_rent_anomalies_statistical(
    df_channels: pd.DataFrame,
    *,
    min_cost_threshold: float = 50_000,
    use_adaptive_threshold: bool = True,
) -> pd.DataFrame:
    """Статистическая детекция аномалий аренды (IQR-метод, аналог v3).
    
    Args:
        df_channels: DataFrame с агрегированными каналами (1 канал = 1 строка)
        min_cost_threshold: Минимальная стоимость аренды для детекции (руб/мес)
        use_adaptive_threshold: Использовать адаптивный порог IQR
        
    Returns:
        DataFrame с добавленными полями диагностики аномалий
    """
    if df_channels is None or df_channels.empty:
        return pd.DataFrame()
    
    required_cols = ["channel", "rent_avg", "cost_branch", "service_type"]
    missing = [c for c in required_cols if c not in df_channels.columns]
    if missing:
        logger.warning(f"Отсутствуют колонки для детекции аномалий аренды: {missing}")
        return df_channels
    
    df = df_channels.copy()
    df["rent_avg"] = pd.to_numeric(df["rent_avg"], errors="coerce")
    df = df[df["rent_avg"].notna() & (df["rent_avg"] > 0)].copy()
    
    if df.empty:
        return df
    
    # Группировка: Филиал затрат + Тип Сервиса
    group_cols = ["cost_branch", "service_type"]
    group_cols_existing = [c for c in group_cols if c in df.columns]
    
    if not group_cols_existing:
        logger.warning("Нет колонок для группировки (cost_branch/service_type)")
        return df
    
    # Статистика IQR
    g = df.groupby(group_cols_existing, dropna=False, observed=True)["rent_avg"]
    
    q1 = g.transform(lambda x: x.quantile(0.25) if x.notna().sum() >= 3 else np.nan)
    q3 = g.transform(lambda x: x.quantile(0.75) if x.notna().sum() >= 3 else np.nan)
    
    df["rent_group_median"] = g.transform(lambda x: x.median() if x.notna().sum() >= 1 else np.nan)
    df["rent_group_q1"] = q1
    df["rent_group_q3"] = q3
    df["rent_group_iqr"] = (q3 - q1).fillna(0)
    
    # Адаптивный порог
    df["_group_size"] = g.transform("size")
    df["_group_std"] = g.transform(lambda x: x.std() if x.notna().sum() >= 2 else np.nan)
    df["_group_cv"] = np.where(
        (df["rent_group_median"].notna()) & (df["rent_group_median"] > 0),
        df["_group_std"] / df["rent_group_median"],
        np.nan
    )
    
    if use_adaptive_threshold:
        df["_adaptive_multiplier"] = df.apply(
            lambda row: _calculate_adaptive_iqr_multiplier(
                int(row["_group_size"]) if pd.notna(row["_group_size"]) else 10,
                row["_group_cv"]
            ),
            axis=1
        )
        effective_multiplier = df["_adaptive_multiplier"]
    else:
        effective_multiplier = 2.0
    
    df["rent_group_upper"] = df["rent_group_q3"] + (effective_multiplier * df["rent_group_iqr"])
    
    df = df.drop(columns=["_group_size", "_group_std", "_group_cv"], errors="ignore")
    if use_adaptive_threshold:
        df = df.drop(columns=["_adaptive_multiplier"], errors="ignore")
    
    df["rent_deviation_ratio"] = np.where(
        df["rent_group_median"] > 0,
        (df["rent_avg"] / df["rent_group_median"]).round(2),
        0.0,
    )
    
    df["rent_anomaly_iqr"] = (df["rent_avg"] > df["rent_group_upper"]) & (df["rent_avg"] >= min_cost_threshold)
    
    # Потенциал экономии
    target_price = df["rent_group_median"] * 1.5
    df["rent_savings_month"] = (df["rent_avg"] - target_price).clip(lower=0)
    df.loc[~df["rent_anomaly_iqr"], "rent_savings_month"] = 0.0
    df["rent_savings_year"] = df["rent_savings_month"] * 12
    
    logger.info(f"Статистическая детекция: найдено {df['rent_anomaly_iqr'].sum()} аномалий аренды (IQR)")
    
    return df


def detect_rent_anomalies_ml(
    df_channels: pd.DataFrame,
    *,
    contamination: float = 0.02,
) -> pd.DataFrame:
    """ML-детекция аномалий аренды (IsolationForest, аналог v3).
    
    Args:
        df_channels: DataFrame с каналами
        contamination: Доля аномалий (default 0.02 = 2%)
        
    Returns:
        DataFrame с добавленными полями ML-детекции
    """
    if df_channels is None or df_channels.empty or len(df_channels) < 50:
        if df_channels is not None:
            df_channels["rent_ml_score"] = 0.0
            df_channels["rent_anomaly_ml"] = 0
        return df_channels
    
    if not HAS_SKLEARN:
        df_channels["rent_ml_score"] = 0.0
        df_channels["rent_anomaly_ml"] = 0
        return df_channels
    
    df = df_channels.copy()
    
    # Признаки для ML
    X = pd.DataFrame(index=df.index)
    safe_rent = pd.to_numeric(df.get("rent_avg", 0), errors="coerce").fillna(0).clip(lower=0)
    X["log_rent"] = np.log1p(safe_rent)
    
    # One-hot encoding категорий
    cat_cols = ["cost_branch", "service_type", "resource_type", "segment"]
    existing_cat = [c for c in cat_cols if c in df.columns]
    if existing_cat:
        dummies = pd.get_dummies(df[existing_cat], drop_first=True, dtype=int)
        X = pd.concat([X, dummies], axis=1)
    
    X = X.fillna(0)
    
    if X.empty or X.shape[1] == 0:
        df["rent_ml_score"] = 0.0
        df["rent_anomaly_ml"] = False
        return df
    
    # Нормализация
    try:
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        X = X_scaled
    except Exception as e:
        logger.warning(f"Ошибка нормализации признаков аренды: {e}")
        X = X.values if hasattr(X, 'values') else X
    
    # IsolationForest
    try:
        model = IsolationForest(
            n_estimators=200,
            contamination=contamination,
            random_state=42,
            n_jobs=-1,
        )
        model.fit(X)
        
        df["rent_ml_score"] = model.decision_function(X)
        df["rent_anomaly_ml"] = (model.predict(X) == -1)
        
        logger.info(f"ML-детекция аренды: найдено {df['rent_anomaly_ml'].sum()} аномалий")
    except Exception as e:
        logger.error(f"Ошибка ML-детекции аренды: {e}")
        df["rent_ml_score"] = 0.0
        df["rent_anomaly_ml"] = False
    
    return df


def detect_rent_anomalies_combined(
    df_channels: pd.DataFrame,
    *,
    min_cost_threshold: float = 50_000,
    contamination: float = 0.02,
) -> pd.DataFrame:
    """Комбинированная детекция аномалий аренды (статистика + ML).
    
    Args:
        df_channels: DataFrame с каналами
        min_cost_threshold: Минимальная стоимость для детекции
        contamination: Доля аномалий для ML
        
    Returns:
        DataFrame с полным набором диагностических полей
    """
    df = detect_rent_anomalies_statistical(df_channels, min_cost_threshold=min_cost_threshold)
    df = detect_rent_anomalies_ml(df, contamination=contamination)
    
    # Комбинированный флаг
    df["rent_anomaly_flag"] = (df.get("rent_anomaly_iqr", 0) == 1) | (df.get("rent_anomaly_ml", 0) == 1)
    
    # Severity Score
    if "rent_anomaly_flag" in df.columns and df["rent_anomaly_flag"].any():
        df["severity_score"] = df.apply(
            lambda row: _calculate_severity_score(
                rent=row.get("rent_avg", 0),
                median=row.get("rent_group_median", 0),
                upper_limit=row.get("rent_group_upper", 0),
                ml_score=row.get("rent_ml_score", 0),
                is_iqr_anomaly=row.get("rent_anomaly_iqr", 0) == 1,
                is_ml_anomaly=row.get("rent_anomaly_ml", 0) == 1
            ),
            axis=1
        )
        
        severity_stats = df.loc[df["rent_anomaly_flag"], "severity_score"]
        if not severity_stats.empty:
            logger.info(f"Severity Score: min={severity_stats.min():.1f}, max={severity_stats.max():.1f}, "
                       f"median={severity_stats.median():.1f}")
    
    total_anomalies = df.get("rent_anomaly_flag", pd.Series(dtype=bool)).sum()
    logger.info(f"✅ Комбинированная детекция: {total_anomalies} аномалий аренды")
    
    return df
