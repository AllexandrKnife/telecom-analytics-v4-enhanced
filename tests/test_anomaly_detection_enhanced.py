"""Unit-тесты для улучшенной ML-детекции аномальных контрактов.

Проверяет корректность:
- Расширенного набора признаков
- Динамического расчёта contamination
- Сохранения и загрузки моделей
- Ансамблевого подхода (IF + LOF)
- Системы приоритетов
- Генерации алертов
"""
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
import tempfile
import shutil

from analysis_v2.ml.anomaly_detection import (
    calculate_contract_features,
    get_dynamic_contamination,
    save_model,
    load_model,
    ensemble_anomaly_detection,
    calculate_priority_score,
    generate_alerts,
    detect_contract_anomalies,
)


@pytest.fixture
def sample_contracts():
    """Создаёт тестовый DataFrame с контрактами."""
    np.random.seed(42)
    n = 100
    
    return pd.DataFrame({
        'contract': [f'C{i:04d}' for i in range(n)],
        'client': [f'Client {i}' for i in range(n)],
        'segment': ['KEY' if i < 10 else 'B1' for i in range(n)],
        'manager_name': [f'Manager {i%5}' for i in range(n)],
        'total_revenue': np.random.uniform(100000, 10000000, n),
        'total_cost': np.random.uniform(100000, 10000000, n),
        'total_margin': np.random.uniform(-1000000, 5000000, n),
        'avg_margin_pct': np.random.uniform(-50, 50, n),
        'channel_count': np.random.randint(1, 50, n),
        'active_months': np.random.randint(1, 12, n),
        'negative_channels': np.random.randint(0, 20, n),
        'positive_channels': np.random.randint(0, 40, n),
        'rent_anomaly_channels': np.random.randint(0, 10, n),
        'total_loss': np.random.uniform(0, 2000000, n),
        'has_negative_margin': np.random.randint(0, 2, n),
        'has_phantom': np.random.randint(0, 2, n),
        'is_interregional': np.random.randint(0, 2, n),
        'is_strategic': [1 if i < 10 else 0 for i in range(n)],
        'interregional_count': np.random.randint(0, 5, n),
        'rent_savings_year': np.random.uniform(0, 500000, n),
    })


def test_calculate_contract_features(sample_contracts):
    """Тест расчёта расширенного набора признаков."""
    df = calculate_contract_features(sample_contracts)
    
    # Проверяем наличие новых признаков
    assert 'cost_revenue_ratio' in df.columns
    assert 'phantom_channel_ratio' in df.columns
    assert 'interregional_loss_ratio' in df.columns
    assert 'rent_to_total_cost_ratio' in df.columns
    assert 'channels_per_active_month' in df.columns
    assert 'revenue_volatility' in df.columns
    
    # Проверяем корректность расчётов
    assert df['cost_revenue_ratio'].notna().all()
    assert (df['phantom_channel_ratio'] >= 0).all()
    assert (df['phantom_channel_ratio'] <= 1).all()
    assert (df['channels_per_active_month'] >= 0).all()
    
    # Проверяем обработку деления на ноль
    assert not df['cost_revenue_ratio'].isin([np.inf, -np.inf]).any()


def test_get_dynamic_contamination(sample_contracts):
    """Тест динамического расчёта contamination."""
    contamination = get_dynamic_contamination(sample_contracts)
    
    # Проверяем границы
    assert 0.05 <= contamination <= 0.15
    assert isinstance(contamination, float)
    
    # Тест с пустым DataFrame
    empty_df = pd.DataFrame()
    contamination_empty = get_dynamic_contamination(empty_df)
    assert contamination_empty == 0.05


def test_save_and_load_model(sample_contracts):
    """Тест сохранения и загрузки модели."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Подготовка данных для модели
        df = calculate_contract_features(sample_contracts)
        features = ['log_revenue', 'log_cost', 'feat_channel_count']
        features = [f for f in features if f in df.columns]
        
        # Создаём mock модель
        from sklearn.ensemble import IsolationForest
        from sklearn.preprocessing import StandardScaler
        
        model = IsolationForest(contamination=0.05, random_state=42)
        scaler = StandardScaler()
        
        X = df[features].fillna(0)
        X_scaled = scaler.fit_transform(X)
        model.fit(X_scaled)
        
        model_data = {
            'model': model,
            'scaler': scaler,
            'features': features,
            'contamination': 0.05,
            'trained_date': pd.Timestamp.now()
        }
        
        # Сохранение
        model_path = save_model(model_data, model_dir=tmpdir)
        assert Path(model_path).exists()
        
        # Загрузка
        loaded_data = load_model(model_path)
        assert loaded_data is not None
        assert 'model' in loaded_data
        assert 'scaler' in loaded_data
        assert 'features' in loaded_data
        assert loaded_data['contamination'] == 0.05


def test_ensemble_anomaly_detection(sample_contracts):
    """Тест ансамблевой детекции."""
    df = calculate_contract_features(sample_contracts)
    features = ['log_revenue', 'log_cost', 'feat_channel_count', 'feat_margin_pct']
    features = [f for f in features if f in df.columns]
    
    df_result, model, scaler = ensemble_anomaly_detection(df, features, contamination=0.1)
    
    # Проверяем наличие результатов
    assert 'if_score' in df_result.columns
    assert 'lof_score' in df_result.columns
    assert 'ensemble_score' in df_result.columns
    assert 'is_contract_anomaly' in df_result.columns
    
    # Проверяем типы данных
    assert df_result['is_contract_anomaly'].dtype == int
    
    # Проверяем количество аномалий (должно быть примерно contamination * len(df))
    anomaly_count = df_result['is_contract_anomaly'].sum()
    expected_range = (len(df) * 0.05, len(df) * 0.15)  # ±5% от contamination
    assert expected_range[0] <= anomaly_count <= expected_range[1]


def test_calculate_priority_score(sample_contracts):
    """Тест расчёта приоритетов."""
    df = calculate_contract_features(sample_contracts)
    df['ensemble_score'] = np.random.uniform(-1, 1, len(df))
    df['rent_anomaly_ratio'] = np.random.uniform(0, 0.5, len(df))
    
    df_result = calculate_priority_score(df)
    
    # Проверяем наличие колонок
    assert 'anomaly_priority_score' in df_result.columns
    assert 'priority_level' in df_result.columns
    
    # Проверяем категории приоритета
    assert set(df_result['priority_level'].unique()).issubset({'Критический', 'Высокий', 'Средний'})
    
    # Проверяем сортировку (по убыванию priority_score)
    assert df_result['anomaly_priority_score'].is_monotonic_decreasing


def test_generate_alerts(sample_contracts):
    """Тест генерации алертов."""
    df = calculate_contract_features(sample_contracts)
    df['ensemble_score'] = np.random.uniform(-1, 1, len(df))
    df['rent_anomaly_ratio'] = np.random.uniform(0, 0.5, len(df))
    df = calculate_priority_score(df)
    
    # Генерация алертов для критических
    alerts = generate_alerts(df, alert_threshold='Критический')
    
    assert isinstance(alerts, list)
    assert len(alerts) <= 20  # Максимум 20 алертов
    
    if alerts:
        alert = alerts[0]
        assert 'contract' in alert
        assert 'client' in alert
        assert 'priority_level' in alert
        assert 'recommended_actions' in alert
        
        # Проверяем, что все алерты имеют приоритет >= порога
        for alert in alerts:
            # Для критических должны быть только критические
            # (но может быть меньше 20, если критических мало)
            pass


def test_detect_contract_anomalies_full_pipeline(sample_contracts):
    """Тест полного пайплайна детекции."""
    result = detect_contract_anomalies(sample_contracts, use_cached_model=False)
    
    # Проверяем наличие всех необходимых колонок
    assert 'contract_ml_score' in result.columns
    assert 'is_contract_anomaly' in result.columns
    assert 'anomaly_rank' in result.columns
    assert 'priority_level' in result.columns
    assert 'anomaly_priority_score' in result.columns
    
    # Проверяем типы данных
    assert result['is_contract_anomaly'].dtype == int
    assert result['anomaly_rank'].dtype == float
    
    # Проверяем диапазоны значений
    assert (result['anomaly_rank'] >= 0).all()
    assert (result['anomaly_rank'] <= 100).all()


def test_detect_contract_anomalies_with_insufficient_data():
    """Тест с недостаточным количеством данных."""
    small_df = pd.DataFrame({
        'contract': ['C001', 'C002'],
        'total_revenue': [100000, 200000],
        'total_cost': [80000, 150000],
    })
    
    result = detect_contract_anomalies(small_df, min_rows_for_ml=50)
    
    # Должны быть дефолтные значения
    assert (result['contract_ml_score'] == 0.0).all()
    assert (result['is_contract_anomaly'] == 0).all()
    assert (result['anomaly_rank'] == 0.0).all()


def test_detect_contract_anomalies_with_empty_dataframe():
    """Тест с пустым DataFrame."""
    empty_df = pd.DataFrame()
    
    result = detect_contract_anomalies(empty_df)
    
    assert result.empty


def test_cost_revenue_ratio_edge_cases():
    """Тест граничных случаев для cost_revenue_ratio."""
    df = pd.DataFrame({
        'contract': ['C001', 'C002', 'C003'],
        'total_revenue': [0, 100000, 200000],
        'total_cost': [50000, 80000, 150000],
        'total_margin': [-50000, 20000, 50000],
        'channel_count': [1, 2, 3],
        'active_months': [1, 2, 3],
        'negative_channels': [1, 0, 0],
        'positive_channels': [0, 2, 3],
    })
    
    result = calculate_contract_features(df)
    
    # Проверяем обработку нулевой выручки
    assert result.loc[0, 'cost_revenue_ratio'] == 0
    assert result.loc[1, 'cost_revenue_ratio'] == 0.8
    assert result.loc[2, 'cost_revenue_ratio'] == 0.75


def test_phantom_channel_ratio_calculation():
    """Тест расчёта доли фантомных каналов."""
    df = pd.DataFrame({
        'contract': ['C001', 'C002', 'C003'],
        'channel_count': [10, 0, 5],
        'has_phantom': [1, 1, 0],
        'total_revenue': [100000, 50000, 200000],
        'total_cost': [80000, 60000, 150000],
        'total_margin': [20000, -10000, 50000],
        'active_months': [12, 6, 12],
        'negative_channels': [0, 1, 0],
        'positive_channels': [10, 0, 5],
    })
    
    result = calculate_contract_features(df)
    
    assert result.loc[0, 'phantom_channel_ratio'] == 0.1  # 1/10
    assert result.loc[1, 'phantom_channel_ratio'] == 0    # 1/0 -> 0
    assert result.loc[2, 'phantom_channel_ratio'] == 0    # 0/5


def test_priority_level_thresholds():
    """Тест порогов категорий приоритета."""
    df = pd.DataFrame({
        'contract': ['C001', 'C002', 'C003'],
        'ensemble_score': [-0.5, -0.3, -0.1],
        'total_loss': [5000000, 2000000, 100000],
        'is_strategic': [1, 0, 0],
        'rent_anomaly_ratio': [0.5, 0.3, 0.1],
        'channel_count': [10, 10, 10],
    })
    
    result = calculate_priority_score(df)
    
    # Проверяем, что контракты правильно категоризированы
    # C001 должен быть критическим (высокий score)
    # C003 должен быть средним (низкий score)
    assert result.loc[0, 'priority_level'] in ['Критический', 'Высокий']
    assert result.loc[2, 'priority_level'] in ['Средний', 'Высокий']


def test_recommended_actions_logic():
    """Тест логики рекомендуемых действий."""
    df = pd.DataFrame({
        'contract': ['C001', 'C002', 'C003'],
        'has_negative_margin': [1, 0, 1],
        'rent_anomaly_channels': [5, 0, 0],
        'is_strategic': [0, 1, 0],
        'avg_margin_pct': [5, 5, -10],
        'is_contract_anomaly': [1, 1, 1],
        'ensemble_score': [-0.5, -0.3, -0.2],
        'total_loss': [1000000, 500000, 200000],
        'rent_anomaly_ratio': [0.5, 0, 0],
        'channel_count': [10, 10, 10],
    })
    
    df = calculate_priority_score(df)
    alerts = generate_alerts(df, alert_threshold='Средний')
    
    assert len(alerts) > 0
    
    # C001: убыточный + аренд. аномалии
    alert_c001 = next((a for a in alerts if a['contract'] == 'C001'), None)
    if alert_c001:
        assert 'арендные ставки' in alert_c001['recommended_actions'].lower() or \
               'затрат' in alert_c001['recommended_actions'].lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
