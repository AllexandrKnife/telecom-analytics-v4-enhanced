"""Модуль ML-детекции аномалий контрактов с улучшениями (v4 enhanced).

Улучшения:
- Расширенный набор признаков (волатильность, соотношения, доли)
- Динамический расчёт contamination
- Сохранение и загрузка моделей (joblib)
- Ансамблевый подход (Isolation Forest + LOF)
- SHAP объяснимость
- Система приоритетов и алертов
- Временные признаки (опционально)
"""
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime
import pandas as pd
import numpy as np
from loguru import logger

try:
    from sklearn.ensemble import IsolationForest
    from sklearn.neighbors import LocalOutlierFactor
    from sklearn.preprocessing import StandardScaler
    import joblib
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False
    logger.warning("scikit-learn не установлен — ML-анализ аномалий контрактов будет пропущен")

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False
    logger.warning("shap не установлен — объяснимость предсказаний будет недоступна")


def calculate_contract_features(df: pd.DataFrame, raw_data: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Рассчитывает расширенный набор признаков для контрактов.
    
    Новые признаки:
    - revenue_volatility: стандартное отклонение выручки по месяцам
    - cost_revenue_ratio: соотношение затрат к выручке
    - phantom_channel_ratio: доля фантомных каналов
    - interregional_loss_ratio: доля убытка от межрегиональных каналов
    - rent_to_total_cost_ratio: доля арендных затрат в общих затратах
    - channels_per_active_month: интенсивность использования
    
    Args:
        df: DataFrame с агрегированными данными по контрактам
        raw_data: Исходные данные для расчёта волатильности (опционально)
        
    Returns:
        DataFrame с дополненными признаками для ML
    """
    df = df.copy()
    
    # Базовые признаки (log1p для финансовых)
    df['log_revenue'] = np.log1p(np.clip(pd.to_numeric(df['total_revenue'], errors='coerce').fillna(0), 0, None))
    df['log_cost'] = np.log1p(np.clip(pd.to_numeric(df['total_cost'], errors='coerce').fillna(0), 0, None))
    df['log_margin'] = pd.to_numeric(df['total_margin'], errors='coerce').fillna(0)
    
    # Новый признак 1: Соотношение затрат к выручке
    df['cost_revenue_ratio'] = np.where(
        df['total_revenue'] > 0,
        df['total_cost'] / df['total_revenue'],
        0
    )
    
    # Новый признак 2: Доля фантомных каналов
    # Проверяем наличие колонки has_phantom или phantom_channels
    if 'has_phantom' in df.columns:
        df['phantom_channel_ratio'] = np.where(
            df['channel_count'] > 0,
            df['has_phantom'].astype(int) / df['channel_count'],
            0
        )
    else:
        df['phantom_channel_ratio'] = 0
    
    # Новый признак 3: Доля убытка от межрегиональных каналов
    if 'interregional_count' in df.columns and 'negative_channels' in df.columns:
        df['interregional_loss_ratio'] = np.where(
            df['negative_channels'] > 0,
            df['interregional_count'] / df['negative_channels'],
            0
        )
    else:
        df['interregional_loss_ratio'] = 0
    
    # Новый признак 4: Доля арендных затрат в общих затратах
    # Используем rent_savings_year как прокси для арендных затрат
    if 'rent_savings_year' in df.columns:
        rent_ratio = np.where(
            df['total_cost'] > 0,
            df['rent_savings_year'] / (df['total_cost'] * 12),  # годовая экономия / годовые затраты
            0
        )
        df['rent_to_total_cost_ratio'] = np.clip(rent_ratio, None, 1.0)  # Ограничиваем 100%
    else:
        df['rent_to_total_cost_ratio'] = 0
    
    # Новый признак 5: Интенсивность использования
    df['channels_per_active_month'] = np.where(
        df['active_months'] > 0,
        df['channel_count'] / df['active_months'],
        0
    )
    
    # Новый признак 6: Волатильность выручки (если raw_data доступны)
    if raw_data is not None and 'Контракт' in raw_data.columns:
        try:
            volatility = raw_data.groupby(['Контракт', pd.Grouper(key='date_calendar', freq='M')])['Выручка'].sum().groupby('Контракт').std()
            df['revenue_volatility'] = df['contract'].map(volatility).fillna(0)
            logger.debug("Рассчитана волатильность выручки для контрактов")
        except Exception as e:
            logger.warning(f"Не удалось рассчитать волатильность: {e}")
            df['revenue_volatility'] = 0
    else:
        df['revenue_volatility'] = 0
    
    # Структурные признаки
    for col in ['channel_count', 'negative_channels', 'positive_channels', 'active_months']:
        if col in df.columns:
            df[f'feat_{col}'] = pd.to_numeric(df[col], errors='coerce').fillna(0)
    
    # Маржа в процентах
    if 'avg_margin_pct' in df.columns:
        df['feat_margin_pct'] = pd.to_numeric(df['avg_margin_pct'], errors='coerce').fillna(0)
    
    # Флаги
    for col in ['has_negative_margin', 'has_phantom', 'is_interregional', 'is_strategic']:
        if col in df.columns:
            df[f'feat_{col}'] = (df[col] == 1).astype(int)
    
    # Доля арендных аномалий
    if 'rent_anomaly_channels' in df.columns:
        df['rent_anomaly_ratio'] = np.where(
            df['channel_count'] > 0,
            df['rent_anomaly_channels'] / df['channel_count'],
            0
        )
    else:
        df['rent_anomaly_ratio'] = 0
    
    return df


def get_dynamic_contamination(df: pd.DataFrame) -> float:
    """Адаптивный расчёт contamination на основе базового уровня проблемных контрактов.
    
    Логика:
    1. Рассчитываем базовый уровень: убыточные + низкомаржинальные с аренд. аномалиями
    2. Устанавливаем contamination = baseline * 1.5 с границами [0.05, 0.15]
    
    Args:
        df: DataFrame с контрактами
        
    Returns:
        float: contamination для Isolation Forest (0.05-0.15)
    """
    total = len(df)
    if total == 0:
        return 0.05
    
    # Подсчёт проблемных контрактов
    loss_count = len(df[df['avg_margin_pct'] < 0]) if 'avg_margin_pct' in df.columns else 0
    
    low_margin_with_rent = 0
    if 'avg_margin_pct' in df.columns and 'rent_anomaly_channels' in df.columns:
        low_margin_with_rent = len(df[
            (df['avg_margin_pct'] < 10) & 
            (df['rent_anomaly_channels'] > 0)
        ])
    
    baseline_anomaly_rate = (loss_count + low_margin_with_rent) / total
    
    # Устанавливаем contamination с границами
    contamination = max(0.05, min(0.15, baseline_anomaly_rate * 1.5))
    
    logger.info(f"Динамический contamination: {contamination:.4f} "
                f"(убыточных: {loss_count}, низкомарж.+аренда: {low_margin_with_rent}, всего: {total})")
    
    return contamination


def save_model(model_data: Dict[str, Any], model_dir: str = 'analysis_v2/ml/models') -> str:
    """Сохраняет обученную модель для воспроизводимости результатов.
    
    Args:
        model_data: Словарь с model, scaler, features, contamination, trained_date
        model_dir: Директория для сохранения
        
    Returns:
        str: Путь к сохранённому файлу
    """
    try:
        model_dir_path = Path(model_dir)
        model_dir_path.mkdir(parents=True, exist_ok=True)
        
        current_month = datetime.now().strftime('%Y%m')
        model_path = model_dir_path / f"isolation_forest_{current_month}.pkl"
        
        joblib.dump(model_data, model_path)
        logger.info(f"Модель сохранена: {model_path}")
        
        return str(model_path)
    except Exception as e:
        logger.error(f"Ошибка сохранения модели: {e}")
        return ""


def load_model(model_path: str) -> Optional[Dict[str, Any]]:
    """Загружает существующую модель.
    
    Args:
        model_path: Путь к файлу модели
        
    Returns:
        Dict с model, scaler, features, contamination, trained_date или None
    """
    try:
        if not Path(model_path).exists():
            return None
        
        model_data = joblib.load(model_path)
        logger.info(f"Модель загружена: {model_path} (обучена: {model_data.get('trained_date', 'unknown')})")
        
        return model_data
    except Exception as e:
        logger.error(f"Ошибка загрузки модели: {e}")
        return None


def ensemble_anomaly_detection(
    df: pd.DataFrame, 
    features: List[str],
    contamination: float = 0.05
) -> Tuple[pd.DataFrame, Any, Any]:
    """Ансамблевая детекция аномалий с использованием IF + LOF.
    
    Args:
        df: DataFrame с признаками
        features: Список имён признаков для обучения
        contamination: Доля аномалий
        
    Returns:
        Tuple[DataFrame, model_if, scaler]: DataFrame с колонками:
        - if_score: Isolation Forest decision_function
        - lof_score: LOF decision_function  
        - ensemble_score: взвешенное среднее (0.7*IF + 0.3*LOF)
        - is_contract_anomaly: финальная бинарная метка
    """
    df = df.copy()
    
    # Подготовка признаков
    X = df[features].fillna(0)
    
    # Нормализация
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    logger.debug(f"Нормализация признаков: mean={X_scaled.mean():.3f}, std={X_scaled.std():.3f}")
    
    # Isolation Forest
    model_if = IsolationForest(
        n_estimators=250,
        contamination=contamination,
        random_state=42,
        n_jobs=-1,
    )
    model_if.fit(X_scaled)
    if_scores = model_if.decision_function(X_scaled)
    
    # Нормализация IF scores к [-1, 1]
    if_scores_norm = (if_scores - if_scores.min()) / (if_scores.max() - if_scores.min() + 1e-10)
    if_scores_norm = if_scores_norm * 2 - 1  # Масштабируем к [-1, 1]
    
    # Local Outlier Factor (с обработкой исключений)
    try:
        model_lof = LocalOutlierFactor(
            n_neighbors=min(20, len(X_scaled) - 1),
            contamination=contamination,
            novelty=True,
            n_jobs=-1
        )
        model_lof.fit(X_scaled)
        lof_scores = model_lof.decision_function(X_scaled)
        
        # Нормализация LOF scores к [-1, 1]
        lof_scores_norm = (lof_scores - lof_scores.min()) / (lof_scores.max() - lof_scores.min() + 1e-10)
        lof_scores_norm = lof_scores_norm * 2 - 1
        
        logger.debug("LOF успешно обучен")
    except Exception as e:
        logger.warning(f"LOF не может быть обучен (недостаточно данных или ошибка): {e}")
        lof_scores = if_scores  # Fallback к IF
        lof_scores_norm = if_scores_norm
    
    # Ансамблевый score (взвешенное среднее)
    ensemble_scores = 0.7 * if_scores_norm + 0.3 * lof_scores_norm
    
    # Финальная метка аномальности (порог -0.1)
    is_anomaly = ensemble_scores < -0.1
    
    # Добавляем результаты в DataFrame
    df['if_score'] = if_scores
    df['lof_score'] = lof_scores
    df['ensemble_score'] = ensemble_scores
    df['is_contract_anomaly'] = is_anomaly.astype(int)
    df['contract_ml_score'] = if_scores  # Для обратной совместимости
    
    anomaly_count = is_anomaly.sum()
    logger.info(f"✅ Ансамблевая детекция: найдено {anomaly_count} аномальных контрактов из {len(df)}")
    
    return df, model_if, scaler


def explain_anomalies(
    model: Any,
    X_scaled: np.ndarray,
    feature_names: List[str],
    df: pd.DataFrame
) -> pd.DataFrame:
    """Добавляет объяснения аномальности через SHAP values.
    
    Args:
        model: Обученная Isolation Forest модель
        X_scaled: Нормализованные признаки
        feature_names: Имена признаков
        df: Исходный DataFrame
        
    Returns:
        DataFrame с колонкой top_anomaly_factors
    """
    # Словарь для перевода технических названий на понятный русский язык
    FEATURE_TRANSLATIONS = {
        'log_revenue': 'Низкая выручка',
        'log_cost': 'Высокие затраты',
        'log_margin': 'Низкая маржа',
        'cost_revenue_ratio': 'Высокое соотношение затрат к выручке',
        'phantom_channel_ratio': 'Много фантомных каналов',
        'interregional_loss_ratio': 'Межрегиональные убытки',
        'rent_to_total_cost_ratio': 'Высокая доля арендных затрат',
        'channels_per_active_month': 'Неэффективное использование каналов',
        'revenue_volatility': 'Нестабильная выручка',
        'feat_channel_count': 'Большое количество каналов',
        'feat_negative_channels': 'Много убыточных каналов',
        'feat_positive_channels': 'Мало прибыльных каналов',
        'feat_active_months': 'Короткий период активности',
        'feat_margin_pct': 'Низкий процент маржи',
        'feat_has_negative_margin': 'Отрицательная маржа',
        'feat_has_phantom': 'Наличие фантомных каналов',
        'feat_is_interregional': 'Межрегиональный контракт',
        'feat_is_strategic': 'Стратегический контракт',
        'rent_anomaly_ratio': 'Аномалии в аренде',
        'channel_count': 'Количество каналов',
        'negative_channels': 'Убыточные каналы',
        'positive_channels': 'Прибыльные каналы',
        'active_months': 'Период активности',
        'margin_pct': 'Процент маржи',
        'has_negative_margin': 'Отрицательная маржа',
        'has_phantom': 'Фантомные каналы',
        'is_interregional': 'Межрегиональность',
        'is_strategic': 'Стратегичность',
    }
    
    df = df.copy()
    
    if not HAS_SHAP:
        df['top_anomaly_factors'] = 'SHAP не установлен'
        return df
    
    try:
        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(X_scaled)
        
        # Для каждого контракта находим топ-3 признака по абсолютному SHAP value
        top_factors = []
        for i in range(len(shap_values)):
            # Получаем абсолютные SHAP values
            abs_shap = np.abs(shap_values[i])
            
            # Топ-3 индекса
            top_indices = np.argsort(abs_shap)[-3:][::-1]
            
            # Формируем строку с понятными объяснениями
            factors = []
            for idx in top_indices:
                feature_name = feature_names[idx]
                shap_val = shap_values[i][idx]
                
                # Переводим название признака на русский
                if feature_name in FEATURE_TRANSLATIONS:
                    readable_name = FEATURE_TRANSLATIONS[feature_name]
                else:
                    # Fallback: базовое форматирование
                    readable_name = feature_name.replace('feat_', '').replace('_', ' ').title()
                
                # Определяем направление влияния
                if shap_val < 0:
                    # Отрицательное SHAP значение = вклад в аномальность
                    impact = f"⚠️ {readable_name}"
                else:
                    # Положительное SHAP значение = снижает аномальность
                    impact = f"✓ {readable_name} (норма)"
                
                factors.append(impact)
            
            # Формируем итоговую строку
            top_factors.append(' • '.join(factors))
        
        df['top_anomaly_factors'] = top_factors
        logger.debug("SHAP объяснения добавлены")
        
    except Exception as e:
        logger.warning(f"Ошибка при расчёте SHAP values: {e}")
        df['top_anomaly_factors'] = 'Ошибка расчёта'
    
    return df


def calculate_priority_score(df: pd.DataFrame) -> pd.DataFrame:
    """Рассчитывает anomaly_priority_score для ранжирования контрактов.
    
    Формула:
    score = abs(ensemble_score) * 0.4 + (total_loss / 1M) * 0.3 + 
            is_strategic * 0.2 + (rent_anomaly_ratio) * 0.1
    
    Args:
        df: DataFrame с результатами детекции
        
    Returns:
        DataFrame с колонками anomaly_priority_score и priority_level
    """
    df = df.copy()
    
    # Компоненты score
    ml_component = np.abs(df['ensemble_score']) * 0.4 if 'ensemble_score' in df.columns else 0
    
    loss_component = 0
    if 'total_loss' in df.columns:
        loss_component = (pd.to_numeric(df['total_loss'], errors='coerce').fillna(0) / 1_000_000) * 0.3
    
    strategic_component = 0
    if 'is_strategic' in df.columns:
        strategic_component = df['is_strategic'].astype(int) * 0.2
    
    rent_component = 0
    if 'rent_anomaly_ratio' in df.columns:
        rent_component = df['rent_anomaly_ratio'] * 0.1
    
    # Итоговый score
    df['anomaly_priority_score'] = ml_component + loss_component + strategic_component + rent_component
    
    # Категория приоритета
    conditions = [
        df['anomaly_priority_score'] <= 0.4,
        (df['anomaly_priority_score'] > 0.4) & (df['anomaly_priority_score'] <= 0.7),
        df['anomaly_priority_score'] > 0.7
    ]
    choices = ['Средний', 'Высокий', 'Критический']
    df['priority_level'] = np.select(conditions, choices, default='Средний')
    
    # Сортировка по приоритету
    df = df.sort_values('anomaly_priority_score', ascending=False)
    
    logger.debug(f"Приоритеты: Критический={len(df[df['priority_level']=='Критический'])}, "
                 f"Высокий={len(df[df['priority_level']=='Высокий'])}, "
                 f"Средний={len(df[df['priority_level']=='Средний'])}")
    
    return df


def generate_alerts(
    df: pd.DataFrame,
    alert_threshold: str = 'Критический'
) -> List[Dict[str, Any]]:
    """Генерирует список алертов для контрактов с высоким приоритетом.
    
    Args:
        df: DataFrame с результатами детекции
        alert_threshold: Минимальный уровень приоритета для алерта
        
    Returns:
        List[Dict] с алертами (топ-20 по anomaly_priority_score)
    """
    # Фильтрация по приоритету
    priority_order = {'Критический': 3, 'Высокий': 2, 'Средний': 1}
    threshold_value = priority_order.get(alert_threshold, 3)
    
    df_filtered = df[df['priority_level'].map(priority_order) >= threshold_value].copy()
    
    # Топ-20
    df_filtered = df_filtered.head(20)
    
    alerts = []
    for _, row in df_filtered.iterrows():
        # Рекомендуемые действия на основе типа проблемы
        recommended_actions = _get_recommended_actions(row)
        
        alert = {
            'contract': row.get('contract', 'N/A'),
            'client': row.get('client', 'N/A'),
            'manager': row.get('manager_name', 'N/A'),
            'priority_level': row.get('priority_level', 'N/A'),
            'total_loss': row.get('total_loss', 0),
            'anomaly_reason': row.get('anomaly_reason', 'N/A'),
            'top_factors': row.get('top_anomaly_factors', 'N/A'),
            'recommended_actions': recommended_actions
        }
        alerts.append(alert)
    
    logger.info(f"Сгенерировано {len(alerts)} алертов (порог: {alert_threshold})")
    
    return alerts


def _get_recommended_actions(row: pd.Series) -> str:
    """Определяет рекомендуемые действия на основе типа проблемы."""
    actions = []
    
    # Убыточный + аренд. аномалии
    if row.get('has_negative_margin', 0) == 1 and row.get('rent_anomaly_channels', 0) > 0:
        actions.append("Пересмотреть арендные ставки")
        actions.append("Проверить корректность учёта затрат")
    
    # Стратегический + низкая маржа
    elif row.get('is_strategic', 0) == 1 and row.get('avg_margin_pct', 100) < 10:
        actions.append("Согласовать с коммерческим директором")
        actions.append("Проанализировать объём услуг")
    
    # ML-аномалия без явной причины
    elif row.get('is_contract_anomaly', 0) == 1:
        actions.append("Провести детальный аудит контракта")
        actions.append("Проверить корректность данных")
    
    # По умолчанию
    else:
        actions.append("Проверить структуру затрат")
        actions.append("Оценить возможность оптимизации")
    
    return "; ".join(actions)


def generate_action_recommendation(row: pd.Series) -> str:
    """Генерирует конкретную рекомендацию по действию для конечного пользователя.
    
    Args:
        row: Строка DataFrame с данными контракта
        
    Returns:
        Текст рекомендации с конкретными действиями
    """
    priority = row.get('priority_level', 'Средний')
    
    if priority == 'Критический':
        # Критические контракты требуют немедленных действий
        if row.get('rent_anomaly_channels', 0) > 0:
            return f"Немедленная эскалация + детальная проверка {int(row.get('rent_anomaly_channels', 0))} проблемных каналов"
        elif row.get('avg_margin_pct', 0) < -10:
            return "Экстренный пересмотр условий контракта, возможна приостановка"
        else:
            return "Немедленное расследование причин аномалии"
    
    elif priority == 'Высокий':
        # Высокий приоритет - действия в течение недели
        if row.get('rent_anomaly_channels', 0) > 0:
            return f"Пересмотр арендных ставок по {int(row.get('rent_anomaly_channels', 0))} каналам в течение недели"
        elif row.get('negative_channels', 0) / max(row.get('channel_count', 1), 1) > 0.5:
            return "Комплексный аудит структуры контракта, вероятна системная проблема"
        else:
            return "Детальный анализ + план оптимизации в течение 5-7 дней"
    
    else:  # Средний
        # Средний приоритет - плановая оптимизация
        if 0 < row.get('rent_anomaly_channels', 0) < 5:
            return f"Точечная оптимизация {int(row.get('rent_anomaly_channels', 0))} проблемных каналов"
        else:
            return "Мониторинг + плановая оптимизация в течение месяца"


def _format_currency(amount: float) -> str:
    """Форматирует сумму в рублях с разделителями по 3 знака.
    
    Args:
        amount: Сумма в рублях
        
    Returns:
        Отформатированная строка, например "1,142,713,000 ₽"
    """
    if abs(amount) >= 1_000_000_000:
        return f"{amount:,.0f} ₽"
    elif abs(amount) >= 1_000_000:
        return f"{amount:,.0f} ₽"
    elif abs(amount) >= 1_000:
        return f"{amount:,.0f} ₽"
    else:
        return f"{amount:,.0f} ₽"


def generate_unified_explanation(row: pd.Series) -> str:
    """Генерирует объединённую колонку "Проблема и действие" для конечного пользователя.
    
    Формат:
    [Символ] [Уровень]: [Диагноз]
    [Детали: цифры, ключевые факты]
    [Основной фактор: SHAP top-1 если ML-аномалия]
    → Действие: [Конкретная рекомендация]
    
    Args:
        row: Строка DataFrame с данными контракта
        
    Returns:
        Многострочный текст с полным объяснением и рекомендацией
    """
    priority = row.get('priority_level', 'Средний')
    
    # Символ и префикс приоритета
    if priority == 'Критический':
        symbol = '■ КРИТИЧНО'
    elif priority == 'Высокий':
        symbol = '● ВЫСОКИЙ'
    else:
        symbol = '▲ СРЕДНИЙ'
    
    # Основной диагноз из бизнес-правил
    diagnosis = row.get('anomaly_reason', 'Аномалия не определена')
    
    # Собираем детали с цифрами
    details = []
    
    # Проблемные каналы
    anomalous = row.get('rent_anomaly_channels', 0) + row.get('other_anomaly_channels', 0)
    total = row.get('channel_count', 0)
    if anomalous > 0 and total > 0:
        details.append(f"{int(anomalous)} из {int(total)} каналов проблемны")
    
    # Убыток
    loss = row.get('total_loss', 0)
    if loss < -100_000:
        details.append(f"убыток {_format_currency(abs(loss))}")
    
    # Потенциал экономии
    savings = row.get('rent_savings_year', 0)
    if savings > 100_000:
        details.append(f"потенциальная экономия {_format_currency(savings)}/год")
    
    # Маржа
    margin = row.get('avg_margin_pct', 0)
    if margin < 0:
        details.append(f"маржа {margin:.1f}%")
    elif margin < 10:
        details.append(f"низкая маржа {margin:.1f}% (норма 15%)")
    
    # SHAP-фактор (только для ML-аномалий с высоким score)
    shap_insight = ""
    ml_score = abs(row.get('ensemble_score', 0))
    if ml_score > 0.15:
        top_factor = row.get('top_anomaly_factors', '')
        if top_factor and '⚠️' in top_factor:
            # Берём только первый фактор
            first_factor = top_factor.split('•')[0].replace('⚠️', '').strip()
            shap_insight = f"\nОсновной фактор: {first_factor}"
    
    # Рекомендация
    action = generate_action_recommendation(row)
    
    # Формируем итоговый текст
    result = f"{symbol}: {diagnosis}"
    if details:
        result += f"\n{', '.join(details)}."
    if shap_insight:
        result += shap_insight
    result += f"\n→ Действие: {action}"
    
    return result


def detect_contract_anomalies(
    df_contracts: pd.DataFrame,
    raw_data: Optional[pd.DataFrame] = None,
    *,
    use_cached_model: bool = True,
    min_rows_for_ml: int = 50,
) -> pd.DataFrame:
    """Главная функция детекции аномалий с улучшениями.
    
    Улучшения:
    - Расширенный набор признаков (6 новых)
    - Динамический contamination
    - Сохранение/загрузка моделей
    - Ансамблевый подход (IF + LOF)
    - SHAP объяснимость
    - Система приоритетов
    
    Args:
        df_contracts: Агрегированные данные по контрактам
        raw_data: Исходные данные для расчёта временных признаков (опционально)
        use_cached_model: Использовать сохранённую модель если существует
        min_rows_for_ml: Минимальное количество контрактов для ML
        
    Returns:
        DataFrame с результатами детекции и приоритизацией
    """
    if df_contracts is None or df_contracts.empty:
        return pd.DataFrame()
    
    logger.info("Запуск улучшенной ML-детекции аномальных контрактов...")
    
    df = df_contracts.copy()
    
    # Слишком мало данных для ML
    if len(df) < min_rows_for_ml:
        logger.warning(f"Недостаточно данных для ML ({len(df)} < {min_rows_for_ml})")
        df["contract_ml_score"] = 0.0
        df["is_contract_anomaly"] = 0
        df["anomaly_rank"] = 0.0
        df["priority_level"] = "Средний"
        df["anomaly_priority_score"] = 0.0
        df["if_score"] = 0.0
        df["lof_score"] = 0.0
        df["ensemble_score"] = 0.0
        df["top_anomaly_factors"] = "Недостаточно данных для ML"
        return df
    
    if not HAS_SKLEARN:
        logger.warning("scikit-learn не установлен")
        df["contract_ml_score"] = 0.0
        df["is_contract_anomaly"] = 0
        df["anomaly_rank"] = 0.0
        df["priority_level"] = "Средний"
        df["anomaly_priority_score"] = 0.0
        df["if_score"] = 0.0
        df["lof_score"] = 0.0
        df["ensemble_score"] = 0.0
        df["top_anomaly_factors"] = "scikit-learn не установлен"
        return df
    
    try:
        # 1. Расчёт признаков
        df = calculate_contract_features(df, raw_data)
        
        # 2. Динамический contamination
        contamination = get_dynamic_contamination(df)
        
        # 3. Список признаков для ML
        features = [
            'log_revenue', 'log_cost', 'log_margin',
            'cost_revenue_ratio', 'phantom_channel_ratio', 'interregional_loss_ratio',
            'rent_to_total_cost_ratio', 'channels_per_active_month', 'revenue_volatility',
            'feat_channel_count', 'feat_negative_channels', 'feat_positive_channels',
            'feat_active_months', 'feat_margin_pct',
            'feat_has_negative_margin', 'feat_has_phantom', 'feat_is_interregional',
            'feat_is_strategic', 'rent_anomaly_ratio'
        ]
        
        # Фильтруем только существующие признаки
        features = [f for f in features if f in df.columns]
        
        if len(features) == 0:
            logger.error("Нет доступных признаков для ML")
            df["contract_ml_score"] = 0.0
            df["is_contract_anomaly"] = 0
            df["anomaly_rank"] = 0.0
            df["priority_level"] = "Средний"
            return df
        
        logger.debug(f"Используется {len(features)} признаков для ML")
        
        # 4. Проверка cached модели
        current_month = datetime.now().strftime('%Y%m')
        model_path = f'analysis_v2/ml/models/isolation_forest_{current_month}.pkl'
        
        model_data = None
        if use_cached_model:
            model_data = load_model(model_path)
        
        if model_data is not None:
            # Используем загруженную модель
            logger.info("Используется cached модель")
            model_if = model_data['model']
            scaler = model_data['scaler']
            
            X = df[features].fillna(0)
            X_scaled = scaler.transform(X)
            
            df['if_score'] = model_if.decision_function(X_scaled)
            df['ensemble_score'] = df['if_score']  # Упрощённо, без LOF
            df['is_contract_anomaly'] = (model_if.predict(X_scaled) == -1).astype(int)
            df['contract_ml_score'] = df['if_score']
        else:
            # 5. Обучение ансамбля
            df, model_if, scaler = ensemble_anomaly_detection(df, features, contamination)
            
            # 6. Сохранение модели
            model_data = {
                'model': model_if,
                'scaler': scaler,
                'features': features,
                'contamination': contamination,
                'trained_date': datetime.now()
            }
            save_model(model_data)
        
        # 7. SHAP объяснения
        X = df[features].fillna(0)
        X_scaled = scaler.transform(X)
        df = explain_anomalies(model_if, X_scaled, features, df)
        
        # 8. Приоритизация
        df = calculate_priority_score(df)
        
        # 9. Anomaly rank (для обратной совместимости)
        df["anomaly_rank"] = (-pd.to_numeric(df["contract_ml_score"], errors="coerce").fillna(0.0)).rank(pct=True) * 100
        df["anomaly_rank"] = df["anomaly_rank"].round(1)
        
        # 10. Генерация объединённой колонки "Проблема и действие" для конечных пользователей
        logger.debug("Генерация объединённых объяснений для пользователей")
        df["unified_explanation"] = df.apply(generate_unified_explanation, axis=1)
        
        # 11. Добавление символов в колонку priority_level для визуального выделения
        priority_symbols = {
            'Критический': '■ Критический',
            'Высокий': '● Высокий',
            'Средний': '▲ Средний'
        }
        df["priority_level_display"] = df["priority_level"].map(priority_symbols).fillna(df["priority_level"])
        
        anomaly_count = df["is_contract_anomaly"].sum()
        logger.info(f"✅ Детекция завершена: {anomaly_count} аномальных контрактов из {len(df)}")
        
    except Exception as e:
        logger.error(f"Ошибка при выполнении ML-детекции: {e}", exc_info=True)
        df["contract_ml_score"] = 0.0
        df["is_contract_anomaly"] = 0
        df["anomaly_rank"] = 0.0
        df["priority_level"] = "Средний"
    
    return df


if __name__ == "__main__":
    # Пример использования
    logger.info("Тестирование модуля anomaly_detection.py")
    
    # Создаём тестовые данные
    test_data = pd.DataFrame({
        'contract': [f'C{i:04d}' for i in range(100)],
        'client': [f'Client {i}' for i in range(100)],
        'segment': ['KEY' if i < 10 else 'B1' for i in range(100)],
        'manager_name': [f'Manager {i%5}' for i in range(100)],
        'total_revenue': np.random.uniform(100000, 10000000, 100),
        'total_cost': np.random.uniform(100000, 10000000, 100),
        'total_margin': np.random.uniform(-1000000, 5000000, 100),
        'avg_margin_pct': np.random.uniform(-50, 50, 100),
        'channel_count': np.random.randint(1, 50, 100),
        'active_months': np.random.randint(1, 12, 100),
        'negative_channels': np.random.randint(0, 20, 100),
        'positive_channels': np.random.randint(0, 40, 100),
        'rent_anomaly_channels': np.random.randint(0, 10, 100),
        'total_loss': np.random.uniform(0, 2000000, 100),
        'has_negative_margin': np.random.randint(0, 2, 100),
        'has_phantom': np.random.randint(0, 2, 100),
        'is_interregional': np.random.randint(0, 2, 100),
        'is_strategic': [1 if i < 10 else 0 for i in range(100)],
        'interregional_count': np.random.randint(0, 5, 100),
        'rent_savings_year': np.random.uniform(0, 500000, 100),
    })
    
    # Запуск детекции
    result = detect_contract_anomalies(test_data, use_cached_model=False)
    
    # Вывод результатов
    logger.info(f"\nРезультаты детекции:")
    logger.info(f"Всего контрактов: {len(result)}")
    logger.info(f"Аномальных: {result['is_contract_anomaly'].sum()}")
    logger.info(f"\nТоп-5 аномальных контрактов:")
    logger.info(result.nlargest(5, 'anomaly_priority_score')[
        ['contract', 'priority_level', 'anomaly_priority_score', 'top_anomaly_factors']
    ])
    
    # Генерация алертов
    alerts = generate_alerts(result, alert_threshold='Высокий')
    logger.info(f"\nСгенерировано алертов: {len(alerts)}")
    if alerts:
        logger.info(f"Первый алерт: {alerts[0]}")
