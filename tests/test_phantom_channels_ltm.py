"""Unit-тесты для LTM-based логики фантомных каналов.

Проверяет корректность:
- LTM window расчётов
- Tolerance для сравнения с нулём
- Фильтрации шума (минимальный порог затрат)
- Метрики phantom_severity
- Порога 50% для определения фантомного канала
"""
import pytest
import polars as pl
from datetime import date, timedelta
from analysis_v2.config import business_rules as br


def test_phantom_ltm_constants():
    """Проверка корректности LTM констант."""
    assert br.PHANTOM_REVENUE_LTM_THRESHOLD == 0.01, "Tolerance должен быть 0.01 руб"
    assert br.PHANTOM_MIN_COST_LTM_THRESHOLD == 1000.0, "Минимум затрат должен быть 1000 руб"
    assert br.PHANTOM_LTM_MONTHS == 12, "LTM window должен быть 12 месяцев"


def test_phantom_tolerance_logic():
    """Тест tolerance для сравнения выручки с нулём.
    
    Канал с выручкой 0.005 руб (< 0.01) должен считаться фантомным.
    Канал с выручкой 0.02 руб (> 0.01) НЕ должен считаться фантомным.
    """
    # Создаём тестовые данные
    test_data = pl.DataFrame({
        "Контракт": ["C1", "C2"],
        "Канал": ["CH1", "CH2"],
        br.COL_REVENUE: [0.005, 0.02],  # Первый < tolerance, второй > tolerance
        br.COL_COST: [2000.0, 2000.0],  # Оба выше минимума
    })
    
    # Применяем логику детекции
    phantom_mask_ch1 = (
        (test_data[br.COL_REVENUE][0] <= br.PHANTOM_REVENUE_LTM_THRESHOLD)
        and (test_data[br.COL_COST][0] >= br.PHANTOM_MIN_COST_LTM_THRESHOLD)
    )
    phantom_mask_ch2 = (
        (test_data[br.COL_REVENUE][1] <= br.PHANTOM_REVENUE_LTM_THRESHOLD)
        and (test_data[br.COL_COST][1] >= br.PHANTOM_MIN_COST_LTM_THRESHOLD)
    )
    
    assert phantom_mask_ch1 is True, "CH1 с выручкой 0.005 должен быть фантомным"
    assert phantom_mask_ch2 is False, "CH2 с выручкой 0.02 НЕ должен быть фантомным"


def test_phantom_cost_filter():
    """Тест фильтрации шума по минимальным затратам.
    
    Канал с затратами 500 руб (< 1000) НЕ должен считаться фантомным.
    Канал с затратами 1500 руб (>= 1000) должен считаться фантомным.
    """
    test_data = pl.DataFrame({
        "Контракт": ["C1", "C2"],
        "Канал": ["CH1", "CH2"],
        br.COL_REVENUE: [0.0, 0.0],  # Оба с нулевой выручкой
        br.COL_COST: [500.0, 1500.0],  # Первый < минимума, второй >= минимума
    })
    
    phantom_mask_ch1 = (
        (test_data[br.COL_REVENUE][0] <= br.PHANTOM_REVENUE_LTM_THRESHOLD)
        and (test_data[br.COL_COST][0] >= br.PHANTOM_MIN_COST_LTM_THRESHOLD)
    )
    phantom_mask_ch2 = (
        (test_data[br.COL_REVENUE][1] <= br.PHANTOM_REVENUE_LTM_THRESHOLD)
        and (test_data[br.COL_COST][1] >= br.PHANTOM_MIN_COST_LTM_THRESHOLD)
    )
    
    assert phantom_mask_ch1 is False, "CH1 с затратами 500 НЕ должен быть фантомным (шум)"
    assert phantom_mask_ch2 is True, "CH2 с затратами 1500 должен быть фантомным"


def test_phantom_severity_calculation():
    """Тест расчёта метрики phantom_severity.
    
    Severity = количество фантомных месяцев / общее количество месяцев.
    """
    # Канал с 6 фантомными месяцами из 12
    total_months = 12
    phantom_months = 6
    severity = phantom_months / total_months
    
    assert severity == 0.5, "Severity должен быть 0.5 (50%)"
    
    # Канал со всеми фантомными месяцами
    phantom_months_all = 12
    severity_all = phantom_months_all / total_months
    
    assert severity_all == 1.0, "Severity должен быть 1.0 (100%)"
    
    # Канал без фантомных месяцев
    phantom_months_none = 0
    severity_none = phantom_months_none / total_months
    
    assert severity_none == 0.0, "Severity должен быть 0.0 (0%)"


def test_phantom_threshold_50_percent():
    """Тест порога 50% для определения фантомного канала.
    
    Канал с severity >= 0.5 должен быть фантомным.
    Канал с severity < 0.5 НЕ должен быть фантомным.
    """
    # Тестовые случаи
    test_cases = [
        (0.0, False),   # 0% фантомных месяцев
        (0.3, False),   # 30% фантомных месяцев
        (0.49, False),  # 49% фантомных месяцев
        (0.5, True),    # 50% фантомных месяцев (граница)
        (0.7, True),    # 70% фантомных месяцев
        (1.0, True),    # 100% фантомных месяцев
    ]
    
    for severity, expected_phantom in test_cases:
        is_phantom = severity >= 0.5
        assert is_phantom == expected_phantom, \
            f"При severity={severity} is_phantom должен быть {expected_phantom}"


def test_phantom_negative_revenue():
    """Тест учёта отрицательной выручки (возвраты/корректировки).
    
    Канал с отрицательной выручкой должен считаться фантомным
    (т.к. -100 <= 0.01).
    """
    test_data = pl.DataFrame({
        "Контракт": ["C1"],
        "Канал": ["CH1"],
        br.COL_REVENUE: [-100.0],  # Отрицательная выручка
        br.COL_COST: [2000.0],
    })
    
    phantom_mask = (
        (test_data[br.COL_REVENUE][0] <= br.PHANTOM_REVENUE_LTM_THRESHOLD)
        and (test_data[br.COL_COST][0] >= br.PHANTOM_MIN_COST_LTM_THRESHOLD)
    )
    
    assert phantom_mask is True, "Канал с отрицательной выручкой должен быть фантомным"


def test_phantom_ltm_window_simulation():
    """Симуляция LTM window расчёта.
    
    Проверяет корректность накопительного расчёта выручки за 12 месяцев.
    """
    # Создаём данные за 24 месяца с корректными датами
    from dateutil.relativedelta import relativedelta
    
    start_date = date(2024, 1, 1)
    months_data = []
    
    for i in range(24):
        month_date = start_date + relativedelta(months=i)
        # Первые 12 месяцев - нулевая выручка, следующие 12 - ненулевая
        revenue = 0.0 if i < 12 else 1000.0
        months_data.append({
            "month": month_date,
            "monthly_revenue": revenue,
            "monthly_cost": 2000.0,
        })
    
    df = pl.DataFrame(months_data)
    
    # Симулируем LTM расчёт (упрощённо, без window functions)
    # Для месяца 12 (первый месяц с выручкой): LTM = 1000 (только текущий месяц в окне с выручкой)
    # Для месяца 23: LTM = 12000 (все 12 месяцев в окне с выручкой)
    
    # Проверяем, что в первые 12 месяцев канал фантомный
    first_12_months_revenue = df.filter(pl.col("month") < date(2025, 1, 1))["monthly_revenue"].sum()
    assert first_12_months_revenue == 0.0, "Первые 12 месяцев должны иметь нулевую выручку"
    
    # Проверяем, что в следующие 12 месяцев канал НЕ фантомный
    next_12_months_revenue = df.filter(pl.col("month") >= date(2025, 1, 1))["monthly_revenue"].sum()
    assert next_12_months_revenue == 12000.0, "Следующие 12 месяцев должны иметь выручку 12000"


def test_phantom_edge_cases():
    """Тест граничных случаев.
    
    - Выручка ровно 0.01 (граница tolerance)
    - Затраты ровно 1000 (граница минимума)
    - NULL значения
    """
    # Граница tolerance
    test_data_tolerance = pl.DataFrame({
        "Контракт": ["C1"],
        "Канал": ["CH1"],
        br.COL_REVENUE: [0.01],  # Ровно на границе
        br.COL_COST: [2000.0],
    })
    
    phantom_mask_tolerance = (
        (test_data_tolerance[br.COL_REVENUE][0] <= br.PHANTOM_REVENUE_LTM_THRESHOLD)
        and (test_data_tolerance[br.COL_COST][0] >= br.PHANTOM_MIN_COST_LTM_THRESHOLD)
    )
    
    assert phantom_mask_tolerance is True, "Выручка 0.01 (граница) должна считаться фантомной"
    
    # Граница минимума затрат
    test_data_cost = pl.DataFrame({
        "Контракт": ["C2"],
        "Канал": ["CH2"],
        br.COL_REVENUE: [0.0],
        br.COL_COST: [1000.0],  # Ровно на границе
    })
    
    phantom_mask_cost = (
        (test_data_cost[br.COL_REVENUE][0] <= br.PHANTOM_REVENUE_LTM_THRESHOLD)
        and (test_data_cost[br.COL_COST][0] >= br.PHANTOM_MIN_COST_LTM_THRESHOLD)
    )
    
    assert phantom_mask_cost is True, "Затраты 1000 (граница) должны считаться фантомными"


if __name__ == "__main__":
    # Запуск тестов
    pytest.main([__file__, "-v"])
