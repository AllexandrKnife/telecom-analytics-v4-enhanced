#!/usr/bin/env python3
"""Анализ критериев фильтрации v3 для листа 04 (межрегиональные убыточные контракты)."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'C:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')

def analyze_sheet04():
    """Анализировать лист 04 из v3."""
    print("Анализ листа 04_Межрег_убыт_контракты из v3...")
    
    v3 = pd.read_excel(V3_REPORT, sheet_name='04_Межрег_убыт_контракты')
    
    print(f"\nВсего строк: {len(v3)}")
    print(f"\nКолонки: {list(v3.columns)}")
    
    # Анализ выручки и затрат
    print(f"\n{'='*80}")
    print("АНАЛИЗ ВЫРУЧКИ И ЗАТРАТ")
    print(f"{'='*80}")
    
    revenue_col = 'Выручка (год), руб'
    cost_col = 'Затраты (год), руб'
    margin_col = 'Маржа контракта (руб)'
    margin_pct_col = 'Маржа контракта (%)'
    
    if revenue_col in v3.columns:
        print(f"\nВыручка:")
        print(f"  Минимум: {v3[revenue_col].min():,.0f} руб")
        print(f"  Максимум: {v3[revenue_col].max():,.0f} руб")
        print(f"  Среднее: {v3[revenue_col].mean():,.0f} руб")
        print(f"  Контрактов с нулевой выручкой: {(v3[revenue_col] == 0).sum()}")
        print(f"  Контрактов с выручкой > 0: {(v3[revenue_col] > 0).sum()}")
    
    if cost_col in v3.columns:
        print(f"\nЗатраты:")
        print(f"  Минимум: {v3[cost_col].min():,.0f} руб")
        print(f"  Максимум: {v3[cost_col].max():,.0f} руб")
        print(f"  Среднее: {v3[cost_col].mean():,.0f} руб")
    
    if margin_col in v3.columns:
        print(f"\nМаржа (руб):")
        print(f"  Минимум: {v3[margin_col].min():,.0f} руб")
        print(f"  Максимум: {v3[margin_col].max():,.0f} руб")
        print(f"  Все отрицательные: {(v3[margin_col] < 0).all()}")
    
    if margin_pct_col in v3.columns:
        print(f"\nМаржа (%):")
        print(f"  Минимум: {v3[margin_pct_col].min():.2f}%")
        print(f"  Максимум: {v3[margin_pct_col].max():.2f}%")
    
    # Детальный вывод контрактов
    print(f"\n{'='*80}")
    print("ДЕТАЛЬНЫЙ СПИСОК КОНТРАКТОВ")
    print(f"{'='*80}")
    
    cols_to_show = ['Контракт', revenue_col, cost_col, margin_col, margin_pct_col]
    cols_existing = [c for c in cols_to_show if c in v3.columns]
    
    print(v3[cols_existing].to_string(index=False))
    
    # Выводы
    print(f"\n{'='*80}")
    print("ВЫВОДЫ")
    print(f"{'='*80}")
    
    has_revenue = (v3[revenue_col] > 0).sum() if revenue_col in v3.columns else 0
    
    if has_revenue > 0:
        print(f"✅ В v3 листе 04 присутствуют контракты с НЕНУЛЕВОЙ выручкой: {has_revenue} из {len(v3)}")
        print(f"   Это означает, что критерий НЕ 'revenue == 0 AND cost > 0' (фантомы)")
        print(f"   Критерий: 'is_interregional AND margin < 0 AND revenue > 0'")
    else:
        print(f"❌ Все контракты в v3 листе 04 имеют нулевую выручку (фантомы)")
        print(f"   Критерий: 'is_interregional AND revenue == 0 AND cost > 0'")
    
    return v3

if __name__ == '__main__':
    df = analyze_sheet04()
