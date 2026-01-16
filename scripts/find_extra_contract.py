#!/usr/bin/env python3
"""Найти лишний контракт в листе 04 v4."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
V4_REPORT = Path('output/v2/telecom_analysis_20260116_201450.xlsx')

def find_extra_contract():
    """Найти лишний контракт в v4."""
    print("Поиск лишнего контракта в листе 04")
    print("="*80)
    
    v3 = pd.read_excel(V3_REPORT, sheet_name='04_Межрег_убыт_контракты')
    v4 = pd.read_excel(V4_REPORT, sheet_name='04_Межрег_убыт_контракты')
    
    print(f"\nv3: {len(v3)} контрактов")
    print(f"v4: {len(v4)} контрактов")
    
    v3_contracts = set(v3['Контракт'])
    v4_contracts = set(v4['Контракт'])
    
    extra_in_v4 = v4_contracts - v3_contracts
    missing_in_v4 = v3_contracts - v4_contracts
    
    print("\n" + "="*80)
    print("ЛИШНИЕ КОНТРАКТЫ В v4 (отсутствуют в v3):")
    print("="*80)
    if extra_in_v4:
        for contract in sorted(extra_in_v4):
            print(f"  {contract}")
            
            row = v4[v4['Контракт'] == contract]
            if not row.empty:
                print(f"    Маржа: {row['Маржа контракта (руб)'].iloc[0]:,.2f} руб")
                print(f"    Выручка: {row['Выручка (год), руб'].iloc[0]:,.2f} руб")
                print(f"    Затраты: {row['Затраты (год), руб'].iloc[0]:,.2f} руб")
                if 'Кол-во межрегиональных (регион)' in row.columns:
                    print(f"    Межрегиональных каналов: {row['Кол-во межрегиональных (регион)'].iloc[0]}")
                if 'Кол-во межфилиальных' in row.columns:
                    print(f"    Межфилиальных каналов: {row['Кол-во межфилиальных'].iloc[0]}")
    else:
        print("  Нет лишних контрактов")
    
    print("\n" + "="*80)
    print("ОТСУТСТВУЮЩИЕ КОНТРАКТЫ В v4 (есть в v3):")
    print("="*80)
    if missing_in_v4:
        for contract in sorted(missing_in_v4):
            print(f"  {contract}")
            
            row = v3[v3['Контракт'] == contract]
            if not row.empty:
                print(f"    Маржа: {row['Маржа контракта (руб)'].iloc[0]:,.2f} руб")
                print(f"    Выручка: {row['Выручка (год), руб'].iloc[0]:,.2f} руб")
                print(f"    Затраты: {row['Затраты (год), руб'].iloc[0]:,.2f} руб")
    else:
        print("  Все контракты из v3 присутствуют в v4")
    
    print("\n" + "="*80)
    print("СПИСОК ВСЕХ КОНТРАКТОВ:")
    print("="*80)
    print("\nv3:")
    for contract in sorted(v3_contracts):
        print(f"  {contract}")
    print("\nv4:")
    for contract in sorted(v4_contracts):
        marker = "⚠️" if contract in extra_in_v4 else "✅"
        print(f"  {marker} {contract}")

if __name__ == '__main__':
    find_extra_contract()
