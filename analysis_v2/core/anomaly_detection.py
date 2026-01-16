"""Модуль ML-детекции аномалий контрактов (адаптация v3 логики для v4)."""
from pathlib import Path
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
    logger.warning("scikit-learn не установлен — ML-анализ аномалий контрактов будет пропущен")


def detect_contract_anomalies(
    df_contracts: pd.DataFrame,
    *,
    contamination: float = 0.01,
    min_rows_for_ml: int = 50,
) -> pd.DataFrame:
    """Запускает IsolationForest для детекции аномалий контрактов (аналог v3).
    
    Args:
        df_contracts: DataFrame с агрегированными контрактами
        contamination: Доля контрактов, считаемых аномальными (default 0.02 = 2%)
        min_rows_for_ml: Минимальное количество контрактов для запуска ML
        
    Returns:
        DataFrame с добавленными колонками:
        - contract_ml_score: оценка аномальности (чем ниже, тем аномальнее)
        - is_contract_anomaly: bool флаг аномальности
        - anomaly_rank: ранг аномальности (0-100)
    """
    if df_contracts is None or df_contracts.empty:
        return pd.DataFrame()
    
    out = df_contracts.copy()
    
    # Слишком мало данных для ML
    if len(out) < min_rows_for_ml:
        out["contract_ml_score"] = 0.0
        out["is_contract_anomaly"] = False
        out["anomaly_rank"] = 0.0
        return out
    
    if not HAS_SKLEARN:
        out["contract_ml_score"] = 0.0
        out["is_contract_anomaly"] = False
        out["anomaly_rank"] = 0.0
        return out
    
    # Подготовка признаков
    X = _prepare_contract_features(out)
    if X.empty or X.shape[1] == 0:
        out["contract_ml_score"] = 0.0
        out["is_contract_anomaly"] = False
        out["anomaly_rank"] = 0.0
        return out
    
    # Нормализация
    try:
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        logger.debug(f"Нормализация признаков контрактов: mean={X_scaled.mean():.3f}, std={X_scaled.std():.3f}")
        X = X_scaled
    except Exception as e:
        logger.warning(f"Ошибка нормализации, используем исходные данные: {e}")
        X = X.values if hasattr(X, 'values') else X
    
    # IsolationForest
    try:
        model = IsolationForest(
            n_estimators=250,
            contamination=contamination,
            random_state=42,
            n_jobs=-1,
        )
        model.fit(X)
        
        out["contract_ml_score"] = model.decision_function(X)
        out["is_contract_anomaly"] = (model.predict(X) == -1)
        out["anomaly_rank"] = (-pd.to_numeric(out["contract_ml_score"], errors="coerce").fillna(0.0)).rank(pct=True) * 100
        out["anomaly_rank"] = out["anomaly_rank"].round(1)
        
        anomaly_count = out["is_contract_anomaly"].sum()
        logger.info(f"✅ ML-детекция: найдено {anomaly_count} аномальных контрактов из {len(out)}")
        
    except Exception as e:
        logger.error(f"Ошибка при выполнении IsolationForest: {e}")
        out["contract_ml_score"] = 0.0
        out["is_contract_anomaly"] = False
        out["anomaly_rank"] = 0.0
    
    return out


def _prepare_contract_features(df: pd.DataFrame) -> pd.DataFrame:
    """Подготавливает матрицу признаков для ML (аналог v3)."""
    X = pd.DataFrame(index=df.index)
    
    # Финансовые признаки (log1p)
    for col, new_col in [
        ("total_revenue", "log_revenue_year"),
        ("total_cost", "log_cost_year"),
    ]:
        if col in df.columns:
            X[new_col] = np.log1p(pd.to_numeric(df[col], errors="coerce").clip(lower=0).fillna(0))
    
    # Структурные признаки
    for col in ["total_margin", "channel_count", "negative_channels", "positive_channels", "active_months"]:
        if col in df.columns:
            X[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    
    # Маржа в процентах
    if "avg_margin_pct" in df.columns:
        X["margin_pct"] = pd.to_numeric(df["avg_margin_pct"], errors="coerce").fillna(0)
    
    # Флаги
    for col in ["has_negative_margin", "has_phantom", "is_interregional"]:
        if col in df.columns:
            X[col] = (df[col] == True).astype(int)
    
    return X.fillna(0)
