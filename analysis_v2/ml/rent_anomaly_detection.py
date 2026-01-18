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
    """Рассчитывает адаптивный множитель IQR на основе CV группы.
    
    Высокий CV → больший multiplier (разброс естественный)
    Низкий CV → меньший multiplier (разброс подозрительный)
    
    Args:
        group_size: Размер группы
        cv: Coefficient of Variation (std / mean)
        
    Returns:
        Множитель IQR (1.5-2.5)
    """
    # Базовый multiplier на основе размера группы
    if group_size < 10:
        base_multiplier = 1.5
    elif group_size < 50:
        base_multiplier = 2.0
    else:
        base_multiplier = 2.5
    
    # Корректировка на основе CV (улучшенная логика)
    if pd.notna(cv):
        if cv > 0.5:  # высокий разброс
            base_multiplier = 2.5
        elif cv > 0.3:  # средний разброс
            base_multiplier = 2.0
        else:  # низкий разброс
            base_multiplier = 1.5
    
    return base_multiplier


def _get_dynamic_contamination_by_group(group_df: pd.DataFrame) -> float:
    """Рассчитывает динамический contamination на основе эмпирической доли выбросов.
    
    Args:
        group_df: DataFrame группы с колонкой rent_anomaly_iqr
        
    Returns:
        Contamination для IsolationForest (0.01-0.15)
    """
    if 'rent_anomaly_iqr' not in group_df.columns:
        return 0.02  # default
    
    # Считаем долю IQR-аномалий как baseline
    iqr_anomaly_rate = group_df['rent_anomaly_iqr'].mean()
    
    # Добавляем запас (ML должен найти чуть больше)
    contamination = min(0.15, max(0.01, iqr_anomaly_rate * 1.3))
    
    return contamination


def _calculate_severity_score_weighted(row: pd.Series) -> float:
    """Рассчитывает взвешенный Severity Score (0-100).
    
    Веса:
    - IQR: 40% (устойчив, но может пропустить многомерные аномалии)
    - ML: 30% (находит сложные паттерны, но может давать FP)
    - Deviation: 30% (прямое отклонение — интуитивно понятно)
    
    Args:
        row: Строка DataFrame с полями rent_anomaly_iqr, rent_anomaly_ml, rent_deviation_ratio
        
    Returns:
        Severity Score (0-100)
    """
    # Базовые компоненты
    iqr_signal = 1 if row.get('rent_anomaly_iqr', False) else 0
    ml_signal = 1 if row.get('rent_anomaly_ml', False) else 0
    deviation = max(0, row.get('rent_deviation_ratio', 1.0) - 1)  # только превышение
    
    # Веса (сумма = 1.0)
    w_iqr = 0.4
    w_ml = 0.3
    w_deviation = 0.3
    
    # Нормализация отклонения (cap на 4× = максимум 100 баллов)
    deviation_normalized = min(deviation / 4.0, 1.0)
    
    severity = (
        iqr_signal * w_iqr * 100 +
        ml_signal * w_ml * 100 +
        deviation_normalized * w_deviation * 100
    )
    
    return min(100.0, severity)


def _calculate_business_adjusted_severity(row: pd.Series) -> float:
    """Корректирует severity с учётом бизнес-факторов.
    
    Усиливающие факторы:
    - Убыточный канал + высокая аренда = критично
    - Высокая потенциальная экономия
    
    Ослабляющие факторы:
    - Очень прибыльный канал (может быть premium)
    - Маленькая аренда (низкий эффект)
    - Стратегический клиент (нужна аккуратность)
    
    Args:
        row: Строка DataFrame с полями severity_score_base, avg_margin_pct, rent_savings_year, etc.
        
    Returns:
        Business-adjusted Severity Score (0-100)
    """
    base_severity = row.get('severity_score_base', 0)
    
    if base_severity == 0:
        return 0.0
    
    # Усиливающие факторы
    multiplier = 1.0
    
    # 1. Убыточный канал + высокая аренда = критично
    margin = row.get('avg_margin_pct', 0)
    if margin < 0 and base_severity > 50:
        multiplier *= 1.3
    
    # 2. Высокая потенциальная экономия
    savings = row.get('rent_savings_year', 0)
    if savings > 1_000_000:
        multiplier *= 1.2
    elif savings > 500_000:
        multiplier *= 1.1
    
    # 3. Стратегический клиент — осторожнее
    if row.get('is_strategic', False):
        multiplier *= 0.9
    
    # Ослабляющие факторы
    
    # 4. Очень прибыльный канал — может быть premium услуга
    if margin > 30:
        multiplier *= 0.8
    
    # 5. Маленькая аренда (< 10k) — даже если аномалия, эффект низкий
    rent = row.get('rent_avg', 0)
    if rent < 10_000:
        multiplier *= 0.7
    
    adjusted_severity = min(100.0, base_severity * multiplier)
    
    return adjusted_severity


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
    
    # Severity Score (старая версия для совместимости)
    if "rent_anomaly_flag" in df.columns and df["rent_anomaly_flag"].any():
        df["severity_score_base"] = df.apply(_calculate_severity_score_weighted, axis=1)
        df["severity_score"] = df.apply(_calculate_business_adjusted_severity, axis=1)
        
        severity_stats = df.loc[df["rent_anomaly_flag"], "severity_score"]
        if not severity_stats.empty:
            logger.info(f"Severity Score: min={severity_stats.min():.1f}, max={severity_stats.max():.1f}, "
                       f"median={severity_stats.median():.1f}")
    
    total_anomalies = df.get("rent_anomaly_flag", pd.Series(dtype=bool)).sum()
    logger.info(f"✅ Комбинированная детекция: {total_anomalies} аномалий аренды")
    
    return df


def detect_rent_anomalies_improved(
    df_channels: pd.DataFrame,
    *,
    min_cost_threshold: float = 50_000,
) -> pd.DataFrame:
    """Улучшенная комбинированная детекция арендных аномалий (v4 enhanced).
    
    Улучшения:
    - Адаптивный IQR multiplier на основе CV группы
    - Динамический contamination для ML
    - Расширенные ML-признаки (8 вместо 4)
    - Взвешенный Severity Score
    - Business-adjusted Severity
    - Многоуровневая фильтрация
    
    Args:
        df_channels: DataFrame с каналами
        min_cost_threshold: Минимальная стоимость для детекции
        
    Returns:
        DataFrame с улучшенной детекцией
    """
    if df_channels is None or df_channels.empty:
        return pd.DataFrame()
    
    if not HAS_SKLEARN:
        logger.warning("scikit-learn не установлен — используется только IQR-метод")
        return detect_rent_anomalies_statistical(df_channels, min_cost_threshold=min_cost_threshold)
    
    df = df_channels.copy()
    df["rent_avg"] = pd.to_numeric(df.get("rent_avg", 0), errors="coerce").fillna(0)
    df = df[df["rent_avg"] > 0].copy()
    
    if df.empty:
        return df
    
    # Группировка по филиалу + тип сервиса
    group_cols = ["cost_branch", "service_type"]
    group_cols_existing = [c for c in group_cols if c in df.columns]
    
    if not group_cols_existing:
        logger.warning("Нет колонок для группировки — используется общая детекция")
        return detect_rent_anomalies_combined(df, min_cost_threshold=min_cost_threshold)
    
    results = []
    
    for group_keys, group in df.groupby(group_cols_existing, dropna=False, observed=True):
        if len(group) < 10:  # недостаточно данных для статистики
            continue
        
        group = group.copy()
        
        # 1. Рассчитать статистику группы
        Q1 = group['rent_avg'].quantile(0.25)
        Q3 = group['rent_avg'].quantile(0.75)
        IQR = Q3 - Q1
        median = group['rent_avg'].median()
        mean = group['rent_avg'].mean()
        std = group['rent_avg'].std()
        cv = std / mean if mean > 0 else 0  # Coefficient of Variation
        
        # 2. Адаптивный IQR multiplier
        iqr_multiplier = _calculate_adaptive_iqr_multiplier(len(group), cv)
        upper_bound = Q3 + iqr_multiplier * IQR
        
        group['rent_group_median'] = median
        group['rent_group_q1'] = Q1
        group['rent_group_q3'] = Q3
        group['rent_group_iqr'] = IQR
        group['rent_group_upper'] = upper_bound
        group['rent_deviation_ratio'] = group['rent_avg'] / median
        group['rent_deviation_from_median'] = group['rent_avg'] - median
        
        group['rent_anomaly_iqr'] = (group['rent_avg'] > upper_bound) & (group['rent_avg'] >= min_cost_threshold)
        
        # Потенциал экономии
        target_price = median * 1.5
        group['rent_savings_month'] = (group['rent_avg'] - target_price).clip(lower=0)
        group.loc[~group['rent_anomaly_iqr'], 'rent_savings_month'] = 0.0
        group['rent_savings_year'] = group['rent_savings_month'] * 12
        
        # 3. Расширенные признаки для ML
        group['rent_to_revenue_ratio'] = np.where(
            group.get('total_revenue', 0) > 0,
            group['rent_avg'] / group['total_revenue'],
            0
        )
        group['rent_to_cost_ratio'] = np.where(
            group.get('total_cost', 0) > 0,
            group['rent_avg'] / group['total_cost'],
            0
        )
        
        # 4. ML детекция с динамическим contamination
        features = [
            'rent_avg',
            'rent_deviation_from_median',
            'rent_deviation_ratio',
            'rent_to_revenue_ratio',
            'rent_to_cost_ratio',
        ]
        
        # Добавляем опциональные признаки если есть
        if 'total_cost' in group.columns:
            features.append('total_cost')
        if 'avg_margin_pct' in group.columns:
            features.append('avg_margin_pct')
        if 'rent_max' in group.columns:
            features.append('rent_max')
        
        X = group[features].fillna(0)
        
        # Проверка на достаточность вариативности
        if X.std().sum() < 0.01:  # все значения почти одинаковые
            group['rent_anomaly_ml'] = 0
            group['rent_ml_score'] = 0.0
        else:
            try:
                scaler = StandardScaler()
                X_scaled = scaler.fit_transform(X)
                
                # Динамический contamination
                contamination = _get_dynamic_contamination_by_group(group)
                
                model = IsolationForest(
                    contamination=contamination,
                    n_estimators=200,
                    max_samples='auto',
                    random_state=42,
                    n_jobs=-1
                )
                
                group['rent_ml_score'] = model.decision_function(X_scaled)
                group['rent_anomaly_ml'] = (model.predict(X_scaled) == -1).astype(int)
            except Exception as e:
                logger.warning(f"Ошибка ML-детекции для группы {group_keys}: {e}")
                group['rent_anomaly_ml'] = 0
                group['rent_ml_score'] = 0.0
        
        # 5. Базовый Severity Score
        group['severity_score_base'] = group.apply(_calculate_severity_score_weighted, axis=1)
        
        # 6. Business-adjusted Severity
        group['severity_score'] = group.apply(_calculate_business_adjusted_severity, axis=1)
        
        # 7. Комбинированный флаг
        group['rent_anomaly_flag'] = (group['rent_anomaly_iqr'] == 1) | (group['rent_anomaly_ml'] == 1)
        
        results.append(group)
    
    # Объединение всех групп
    if not results:
        return df
    
    df_result = pd.concat(results, ignore_index=True)
    
    total_anomalies = df_result.get('rent_anomaly_flag', pd.Series(dtype=bool)).sum()
    logger.info(f"✅ Улучшенная детекция: {total_anomalies} аномалий аренды")
    
    return df_result


def filter_rent_anomalies_multilevel(df: pd.DataFrame) -> pd.DataFrame:
    """Многоуровневая фильтрация арендных аномалий.
    
    Критерии (ИЛИ):
    1. Высокий Severity (>= 60)
    2. Оба метода согласны (IQR + ML)
    3. Большое отклонение (>= 2× медианы)
    4. Высокая потенциальная экономия (>= 500k)
    5. Убыточный канал с арендной аномалией
    
    Args:
        df: DataFrame с результатами детекции
        
    Returns:
        Отфильтрованный DataFrame
    """
    if df.empty:
        return df
    
    condition = (
        # Критерий 1: Высокий Severity
        (df.get('severity_score', 0) >= 60) |
        
        # Критерий 2: Оба метода согласны
        ((df.get('rent_anomaly_iqr', 0) == 1) & (df.get('rent_anomaly_ml', 0) == 1)) |
        
        # Критерий 3: Большое отклонение
        (df.get('rent_deviation_ratio', 1.0) >= 2.0) |
        
        # Критерий 4: Высокая потенциальная экономия
        (df.get('rent_savings_year', 0) >= 500_000) |
        
        # Критерий 5: Убыточный канал с арендной аномалией
        ((df.get('avg_margin_pct', 0) < 0) & 
         ((df.get('rent_anomaly_iqr', 0) == 1) | (df.get('rent_anomaly_ml', 0) == 1)))
    )
    
    filtered = df[condition].copy()
    
    logger.info(f"Многоуровневая фильтрация: {len(filtered)} из {len(df)} каналов прошли фильтр")
    
    return filtered


def _format_currency(amount: float) -> str:
    """Форматирует сумму с разделителями тысяч.
    
    Args:
        amount: Сумма в рублях
        
    Returns:
        Отформатированная строка (например: "1,142,713,094 ₽")
    """
    if pd.isna(amount) or amount == 0:
        return "0 ₽"
    
    return f"{amount:,.0f} ₽".replace(",", " ")


def calculate_rent_priority_level(row: pd.Series) -> str:
    """Определяет уровень приоритета для арендной аномалии.
    
    Уровни:
    - Критический (>= 70): Убыточный канал + высокая аренда + большая экономия
    - Высокий (50-70): Значительное отклонение или высокая экономия
    - Средний (< 50): Умеренная аномалия
    
    Args:
        row: Строка DataFrame с полями severity_score, avg_margin_pct, rent_savings_year
        
    Returns:
        Уровень приоритета: "Критический", "Высокий", "Средний"
    """
    severity = row.get('severity_score', 0)
    margin = row.get('avg_margin_pct', 0)
    savings = row.get('rent_savings_year', 0)
    
    # Критический: убыточный + высокий severity ИЛИ очень высокая экономия
    if (margin < 0 and severity >= 60) or savings >= 1_000_000:
        return "Критический"
    
    # Высокий: средний-высокий severity ИЛИ значительная экономия
    if severity >= 50 or savings >= 500_000:
        return "Высокий"
    
    # Средний: всё остальное
    return "Средний"


def generate_rent_unified_explanation(row: pd.Series) -> str:
    """Генерирует объединённое объяснение для арендной аномалии.
    
    Структура:
    1. Заголовок с приоритетом
    2. Диагноз (тип аномалии)
    3. Детали (отклонение, экономия, маржа)
    4. Рекомендация
    
    Args:
        row: Строка DataFrame с полями детекции
        
    Returns:
        Объединённое объяснение
    """
    priority = row.get('rent_priority_level', 'Средний')
    
    # Заголовок
    if priority == "Критический":
        header = "■ КРИТИЧНО:"
    elif priority == "Высокий":
        header = "● ВНИМАНИЕ:"
    else:
        header = "▲ ИНФОРМАЦИЯ:"
    
    # Диагноз
    rent_avg = row.get('rent_avg', 0)
    median = row.get('rent_group_median', 0)
    deviation_ratio = row.get('rent_deviation_ratio', 1.0)
    
    if deviation_ratio >= 3.0:
        diagnosis = f"Экстремально завышенная аренда ({deviation_ratio:.1f}× медианы группы)"
    elif deviation_ratio >= 2.0:
        diagnosis = f"Значительно завышенная аренда ({deviation_ratio:.1f}× медианы группы)"
    else:
        diagnosis = f"Завышенная аренда ({deviation_ratio:.1f}× медианы группы)"
    
    # Детали
    details = []
    
    # Текущая аренда vs медиана
    details.append(f"текущая {_format_currency(rent_avg)}/мес, медиана группы {_format_currency(median)}/мес")
    
    # Потенциальная экономия
    savings = row.get('rent_savings_year', 0)
    if savings > 0:
        details.append(f"потенциальная экономия {_format_currency(savings)}/год")
    
    # Маржа канала
    margin = row.get('avg_margin_pct', 0)
    if margin < 0:
        details.append(f"убыточный канал (маржа {margin:.1f}%)")
    elif margin < 10:
        details.append(f"низкая маржа {margin:.1f}%")
    
    # Методы детекции
    iqr = row.get('rent_anomaly_iqr', False)
    ml = row.get('rent_anomaly_ml', False)
    if iqr and ml:
        details.append("подтверждено IQR + ML")
    elif iqr:
        details.append("детектировано IQR-методом")
    elif ml:
        details.append("детектировано ML-методом")
    
    # Рекомендация
    if priority == "Критический":
        action = "→ Действие: Немедленная проверка условий аренды + переговоры с поставщиком"
    elif priority == "Высокий":
        action = "→ Действие: Запросить обоснование стоимости + рассмотреть альтернативы"
    else:
        action = "→ Действие: Мониторинг + плановая оптимизация при возможности"
    
    # Собираем всё вместе
    explanation = f"{header} {diagnosis}\n"
    explanation += ", ".join(details) + ".\n"
    explanation += action
    
    return explanation


def add_rent_priority_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Добавляет колонки приоритета и объяснения для арендных аномалий.
    
    Добавляемые колонки:
    - rent_priority_level: Критический/Высокий/Средний
    - rent_priority_level_display: ■ Критический / ● Высокий / ▲ Средний
    - rent_unified_explanation: Объединённое объяснение
    
    Args:
        df: DataFrame с результатами детекции
        
    Returns:
        DataFrame с добавленными колонками
    """
    if df.empty:
        return df
    
    df = df.copy()
    
    # Уровень приоритета
    df['rent_priority_level'] = df.apply(calculate_rent_priority_level, axis=1)
    
    # Приоритет с символами для отображения
    df['rent_priority_level_display'] = df['rent_priority_level'].map({
        'Критический': '■ Критический',
        'Высокий': '● Высокий',
        'Средний': '▲ Средний'
    })
    
    # Объединённое объяснение
    df['rent_unified_explanation'] = df.apply(generate_rent_unified_explanation, axis=1)
    
    logger.info(f"Добавлены колонки приоритета и объяснения для {len(df)} каналов")
    
    return df
