#!/usr/bin/env python3
"""Детальное сравнение контрактов в листе 04 v3 vs v4."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'C:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
V4_REPORT = Path('output/v2/telecom_analysis_20260116_115014.xlsx')

def compare_sheet04():
    """Сравнить контракты в листе 04."""
    print("Сравнение листа 04: Межрегиональные убыточные контракты")
    print("="*80)
    
    v3 = pd.read_excel(V3_REPORT, sheet_name='04_Межрег_убыт_контракты')
    v4 = pd.read_excel(V4_REPORT, sheet_name='04_Межрег_убыт_контракты')
    
    print(f"\nv3: {len(v3)} контрактов")
    print(f"v4: {len(v4)} контрактов")
    print(f"Разница: {len(v3) - len(v4)} контрактов")
    
    # Списки контрактов
    v3_contracts = set(v3['Контракт'].tolist())
    v4_contracts = set(v4['Контракт'].tolist())
    
    print(f"\n{'='*80}")
    print("КОНТРАКТЫ В v3:")
    print(f"{'='*80}")
    for contract in sorted(v3_contracts):
        print(f"  {contract}")
    
    print(f"\n{'='*80}")
    print("КОНТРАКТЫ В v4:")
    print(f"{'='*80}")
    for contract in sorted(v4_contracts):
        print(f"  {contract}")
    
    # Отсутствующие в v4
    missing_in_v4 = v3_contracts - v4_contracts
    if missing_in_v4:
        print(f"\n{'='*80}")
        print(f"❌ ОТСУТСТВУЮТ В v4 ({len(missing_in_v4)} контрактов):")
        print(f"{'='*80}")
        for contract in sorted(missing_in_v4):
            # Найти детали в v3
            row = v3[v3['Контракт'] == contract].iloc[0]
            print(f"\n  Контракт: {contract}")
            print(f"    Выручка: {row['Выручка (год), руб']:,.0f} руб")
            print(f"    Затраты: {row['Затраты (год), руб']:,.0f} руб")
            print(f"    Маржа: {row['Маржа контракта (руб)']:,.0f} руб ({row['Маржа контракта (%)']:.2f}%)")
            print(f"    Регион затрат: {row['Регион затрат']}")
            print(f"    Регион выручки: {row['Регион выручки']}")
    
    # Лишние в v4
    extra_in_v4 = v4_contracts - v3_contracts
    if extra_in_v4:
        print(f"\n{'='*80}")
        print(f"⚠️ ЛИШНИЕ В v4 ({len(extra_in_v4)} контрактов):")
        print(f"{'='*80}")
        for contract in sorted(extra_in_v4):
            print(f"  {contract}")
    
    # Общие контракты
    common = v3_contracts & v4_contracts
    if common:
        print(f"\n{'='*80}")
        print(f"✅ ОБЩИЕ КОНТРАКТЫ ({len(common)}):")
        print(f"{'='*80}")
        for contract in sorted(common):
            print(f"  {contract}")
    
    print(f"\n{'='*80}")
    print("ВЫВОДЫ:")
    print(f"{'='*80}")
    print(f"v4 находит только {len(v4_contracts)} из {len(v3_contracts)} контрактов v3")
    print(f"Отсутствует {len(missing_in_v4)} контрактов")
    
    if missing_in_v4:
        print(f"\nВозможные причины:")
        print(f"  1. Дополнительные критерии фильтрации в v3 (минимальный порог выручки/затрат)")
        print(f"  2. Различия в определении 'межрегиональности'")
        print(f"  3. Различия в агрегации данных")
    
    return v3, v4, missing_in_v4

if __name__ == '__main__':
    v3, v4, missing = compare_sheet04()
