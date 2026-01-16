#!/usr/bin/env python3
"""Извлечение baseline метрик из эталонного отчёта v3."""
import pandas as pd
from pathlib import Path
import json

V3_REPORT = Path(r'C:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')

def extract_baseline():
    """Извлечь все baseline метрики из v3."""
    print("Извлечение baseline метрик из v3...")
    
    # Загрузить все листы
    sheets = pd.read_excel(V3_REPORT, sheet_name=None)
    
    baseline = {
        'source_file': str(V3_REPORT),
        'total_rows': 530,  # из документации
    }
    
    # Подсчёт строк по листам
    print("\nКоличество строк по листам:")
    for name, df in sheets.items():
        count = len(df)
        print(f"  {name}: {count} строк")
        
        # Сохранить в baseline
        sheet_key = name.replace('_', '_').lower()
        baseline[f'{sheet_key}_rows'] = count
    
    # Анализ фантомных каналов (лист 03)
    if '03_Фантомные_каналы' in sheets:
        phantom = sheets['03_Фантомные_каналы']
        print(f"\nАнализ фантомных каналов:")
        print(f"  Строк: {len(phantom)}")
        print(f"  Колонки: {list(phantom.columns)[:5]}")
        
        # Попытка извлечь суммарные затраты
        cost_col = None
        for col in phantom.columns:
            if 'затрат' in col.lower() and 'год' in col.lower():
                cost_col = col
                break
        
        if cost_col:
            total_cost = phantom[cost_col].sum()
            print(f"  Суммарные затраты фантомов: {total_cost:,.2f} руб")
            baseline['phantom_total_cost'] = float(total_cost)
    
    # Анализ аномальных контрактов (лист 01)
    if '01_Аномальные_контракты' in sheets:
        anom_contracts = sheets['01_Аномальные_контракты']
        print(f"\nАнализ аномальных контрактов:")
        print(f"  Строк: {len(anom_contracts)}")
        
        # Попытка извлечь суммарную выручку/затраты
        for col in anom_contracts.columns:
            if 'выручк' in col.lower() and 'год' in col.lower():
                total_revenue = anom_contracts[col].sum()
                print(f"  Суммарная выручка аномальных: {total_revenue:,.2f} руб")
                baseline['anomalous_contracts_revenue'] = float(total_revenue)
            if 'затрат' in col.lower() and 'год' in col.lower():
                total_cost = anom_contracts[col].sum()
                print(f"  Суммарные затраты аномальных: {total_cost:,.2f} руб")
                baseline['anomalous_contracts_cost'] = float(total_cost)
    
    # Сохранить baseline
    baseline_file = Path('V3_BASELINE.json')
    with open(baseline_file, 'w', encoding='utf-8') as f:
        json.dump(baseline, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Baseline сохранён в {baseline_file}")
    print(f"\nИзвлечённые метрики:")
    for key, value in baseline.items():
        if key != 'source_file':
            print(f"  {key}: {value}")
    
    return baseline

if __name__ == '__main__':
    baseline = extract_baseline()
