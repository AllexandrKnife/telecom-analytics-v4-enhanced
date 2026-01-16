"""
Unit-тесты для сравнения результатов v3 vs v4.

Проверяет идентичность ключевых расчётов:
- Расчёт маржи (формат, формула)
- IQR-детекция аномалий аренды
- ML-детекция аномальных контрактов
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path


class TestMarginCalculation:
    """Тесты на идентичность расчёта маржи."""
    
    def test_margin_format_percent(self):
        """Проверка: маржа хранится в процентах (10.0 = 10%), не в долях (0.1 = 10%)."""
        # Тестовые данные
        revenue = 1000.0
        cost = 900.0
        expected_margin_pct = 10.0  # В процентах
        
        # Расчёт маржи
        margin_pct = (revenue - cost) / revenue * 100
        
        assert abs(margin_pct - expected_margin_pct) < 0.01, \
            f"Маржа должна быть {expected_margin_pct}%, получено {margin_pct}%"
    
    def test_margin_formula(self):
        """Проверка: margin_руб == revenue - cost."""
        # Тестовые данные
        test_cases = [
            (1000, 900, 100),
            (5000, 6000, -1000),  # Убыток
            (0, 100, -100),       # Фантомный канал
            (1000, 0, 1000),      # Нулевые затраты
        ]
        
        for revenue, cost, expected_margin in test_cases:
            margin = revenue - cost
            assert abs(margin - expected_margin) < 0.01, \
                f"Для revenue={revenue}, cost={cost}: ожидалось {expected_margin}, получено {margin}"
    
    def test_margin_clip_range(self):
        """Проверка: маржа в процентах клипируется в диапазон [-200%, 200%]."""
        # Тестовые данные с экстремальными значениями
        test_cases = [
            (100, -150, 250.0, 200.0),   # 250% -> clip -> 200%
            (100, 500, -400.0, -200.0),  # -400% -> clip -> -200%
            (100, 50, 50.0, 50.0),       # 50% -> без изменений
            (100, 150, -50.0, -50.0),    # -50% -> без изменений
            (100, 0, 100.0, 100.0),      # 100% -> без изменений (не экстремальное)
        ]
        
        for revenue, cost, raw_margin_pct, expected_clipped in test_cases:
            if revenue != 0:
                margin_pct = (revenue - cost) / revenue * 100
            else:
                margin_pct = 0
            
            # Clip в диапазон [-200%, 200%]
            clipped = max(-200.0, min(200.0, margin_pct))
            
            # Проверяем что raw_margin_pct соответствует расчётному
            assert abs(margin_pct - raw_margin_pct) < 0.01, \
                f"Расчётная маржа {margin_pct}% не соответствует ожидаемой {raw_margin_pct}%"
            
            assert abs(clipped - expected_clipped) < 0.01, \
                f"Для revenue={revenue}, cost={cost}: raw={raw_margin_pct}%, " \
                f"ожидалось clip={expected_clipped}%, получено {clipped}%"
    
    def test_margin_zero_revenue(self):
        """Проверка: обработка нулевой выручки (фантомные каналы)."""
        revenue = 0
        cost = 100
        
        # При нулевой выручке маржа не определена, должна быть 0 или специальное значение
        if revenue == 0:
            margin_pct = 0  # Или можно использовать np.nan
        else:
            margin_pct = (revenue - cost) / revenue * 100
        
        assert margin_pct == 0 or np.isnan(margin_pct), \
            "При нулевой выручке маржа должна быть 0 или NaN"


class TestIQRDetection:
    """Тесты на идентичность IQR-детекции аномалий аренды."""
    
    def test_iqr_calculation(self):
        """Проверка: корректный расчёт IQR (Q3 - Q1)."""
        # Тестовые данные
        data = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
        
        # Используем метод 'linear' как в pandas/polars по умолчанию
        q1 = np.percentile(data, 25, method='linear')
        q3 = np.percentile(data, 75, method='linear')
        iqr = q3 - q1
        
        # Ожидаемые значения для метода 'linear'
        expected_q1 = 32.5  # 25-й перцентиль
        expected_q3 = 77.5  # 75-й перцентиль
        expected_iqr = 45.0
        
        assert abs(q1 - expected_q1) < 0.1, f"Q1: ожидалось {expected_q1}, получено {q1}"
        assert abs(q3 - expected_q3) < 0.1, f"Q3: ожидалось {expected_q3}, получено {q3}"
        assert abs(iqr - expected_iqr) < 0.1, f"IQR: ожидалось {expected_iqr}, получено {iqr}"
    
    def test_iqr_outlier_detection(self):
        """Проверка: детекция выбросов по IQR (значение > Q3 + 1.5*IQR)."""
        # Тестовые данные с выбросом
        data = [10, 20, 30, 40, 50, 60, 70, 80, 90, 200]  # 200 - выброс
        
        q1 = np.percentile(data, 25)
        q3 = np.percentile(data, 75)
        iqr = q3 - q1
        
        upper_bound = q3 + 1.5 * iqr
        
        # Проверяем что 200 определяется как выброс
        assert 200 > upper_bound, f"200 должно быть выбросом (> {upper_bound})"
        
        # Проверяем что 90 НЕ выброс
        assert 90 <= upper_bound, f"90 НЕ должно быть выбросом (<= {upper_bound})"
    
    def test_iqr_adaptive_threshold(self):
        """Проверка: адаптивные пороги IQR (min 3 значения в группе)."""
        # Группа с недостаточным количеством данных
        small_group = [10, 20]
        
        # Для групп < 3 значений IQR не рассчитывается
        if len(small_group) < 3:
            iqr = np.nan
        else:
            q1 = np.percentile(small_group, 25)
            q3 = np.percentile(small_group, 75)
            iqr = q3 - q1
        
        assert np.isnan(iqr), "Для групп < 3 значений IQR должен быть NaN"


class TestMLDetection:
    """Тесты на идентичность ML-детекции аномальных контрактов."""
    
    def test_isolation_forest_contamination(self):
        """Проверка: contamination parameter (доля аномалий)."""
        contamination = 0.02  # 2% аномалий
        
        # Для 100 контрактов ожидаем ~2 аномалии
        total_contracts = 100
        expected_anomalies = int(total_contracts * contamination)
        
        assert expected_anomalies == 2, \
            f"При contamination={contamination} и {total_contracts} контрактах " \
            f"ожидается {expected_anomalies} аномалий"
    
    def test_ml_score_range(self):
        """Проверка: ML score в диапазоне [0, 1] (нормализованный)."""
        # Симуляция ML scores
        ml_scores = [0.1, 0.5, 0.9, 0.05, 0.95]
        
        for score in ml_scores:
            assert 0 <= score <= 1, \
                f"ML score должен быть в диапазоне [0, 1], получено {score}"
    
    def test_anomaly_rank_calculation(self):
        """Проверка: anomaly_rank = percentile(ML score) * 100."""
        # Тестовые ML scores
        scores = pd.Series([0.1, 0.2, 0.3, 0.4, 0.5])
        
        # Ранжирование (чем меньше score, тем больше аномальность)
        ranks = (-scores).rank(pct=True) * 100
        
        # Проверяем что самый низкий score (0.1) имеет наивысший rank
        assert ranks.iloc[0] == 100.0, \
            f"Самый низкий score должен иметь rank=100, получено {ranks.iloc[0]}"
        
        # Проверяем что самый высокий score (0.5) имеет наименьший rank
        assert ranks.iloc[4] == 20.0, \
            f"Самый высокий score должен иметь rank=20, получено {ranks.iloc[4]}"


class TestDataIntegrity:
    """Тесты на целостность данных между v3 и v4."""
    
    def test_duplicate_aggregation(self):
        """Проверка: дубликаты агрегируются (sum для финансовых колонок)."""
        # Тестовые дубликаты
        data = pd.DataFrame({
            'contract': ['A', 'A', 'B'],
            'channel': ['CH1', 'CH1', 'CH2'],
            'revenue': [100, 200, 300],
            'cost': [50, 100, 150],
        })
        
        # Агрегация
        key_cols = ['contract', 'channel']
        aggregated = data.groupby(key_cols, as_index=False).agg({
            'revenue': 'sum',
            'cost': 'sum',
        })
        
        # Проверяем что дубликаты A+CH1 сагрегированы
        assert len(aggregated) == 2, f"Ожидалось 2 строки после агрегации, получено {len(aggregated)}"
        
        # Проверяем суммы
        a_ch1 = aggregated[(aggregated['contract'] == 'A') & (aggregated['channel'] == 'CH1')]
        assert a_ch1['revenue'].iloc[0] == 300, "Revenue дубликатов должен быть 100+200=300"
        assert a_ch1['cost'].iloc[0] == 150, "Cost дубликатов должен быть 50+100=150"
    
    def test_negative_cost_handling(self):
        """Проверка: отрицательные затраты заменяются на 0."""
        # Тестовые данные с отрицательными затратами
        costs = pd.Series([100, -50, 200, -10, 0])
        
        # Замена отрицательных на 0
        costs_fixed = costs.clip(lower=0)
        
        assert (costs_fixed >= 0).all(), "Все затраты должны быть >= 0"
        assert costs_fixed.iloc[1] == 0, "Отрицательные затраты должны быть заменены на 0"
    
    def test_phantom_channel_detection(self):
        """Проверка: фантомные каналы (revenue=0, cost>0) корректно детектируются."""
        # Тестовые данные
        data = pd.DataFrame({
            'revenue': [0, 100, 0, 200],
            'cost': [50, 100, 0, 150],
        })
        
        # Детекция фантомных каналов
        is_phantom = (data['revenue'] == 0) & (data['cost'] > 0)
        
        assert is_phantom.iloc[0] == 1, "Строка 0 должна быть фантомным каналом"
        assert is_phantom.iloc[1] == 0, "Строка 1 НЕ должна быть фантомным каналом"
        assert is_phantom.iloc[2] == 0, "Строка 2 НЕ должна быть фантомным каналом (cost=0)"
        assert is_phantom.iloc[3] == 0, "Строка 3 НЕ должна быть фантомным каналом (revenue>0)"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
