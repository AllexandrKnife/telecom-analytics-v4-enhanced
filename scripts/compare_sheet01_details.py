#!/usr/bin/env python3
"""Детальное сравнение листа 01 между v3 и v4."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
V4_REPORT = Path('output/v2/telecom_analysis_20260116_214035.xlsx')

def compare_sheet01():
    """Детальное сравнение листа 01."""
    print("="*80)
    print("ДЕТАЛЬНОЕ СРАВНЕНИЕ ЛИСТА 01: АНОМАЛЬНЫЕ КОНТРАКТЫ")
    print("="*80)
    
    v3_df = pd.read_excel(V3_REPORT, sheet_name='01_Аномальные_контракты')
    v4_df = pd.read_excel(V4_REPORT, sheet_name='01_Аномальные_контракты')
    
    print(f"\nКоличество строк: v3={len(v3_df)}, v4={len(v4_df)}")
    print(f"Количество колонок: v3={len(v3_df.columns)}, v4={len(v4_df.columns)}")
    
    # Сравнение контрактов
    v3_contracts = set(v3_df['Контракт'].tolist())
    v4_contracts = set(v4_df['Контракт'].tolist())
    
    common = v3_contracts & v4_contracts
    only_v3 = v3_contracts - v4_contracts
    only_v4 = v4_contracts - v3_contracts
    
    print(f"\n{'='*80}")
    print("КОНТРАКТЫ:")
    print('='*80)
    print(f"Общие контракты: {common}")
    print(f"Только в v3: {only_v3}")
    print(f"Только в v4: {only_v4}")
    
    # Детальное сравнение каждого контракта
    print(f"\n{'='*80}")
    print("ДЕТАЛЬНОЕ СРАВНЕНИЕ КОНТРАКТОВ:")
    print('='*80)
    
    print("\n--- V3 КОНТРАКТЫ ---")
    for idx, row in v3_df.iterrows():
        print(f"\n{idx+1}. Контракт: {row['Контракт']}")
        print(f"   Клиент: {row['Наименование клиента']}")
        print(f"   Сегмент: {row.get('Сегмент', 'N/A')}")
        print(f"   Стратегический: {row.get('Стратегический', 'N/A')}")
        print(f"   Причина аномалии: {row.get('Причина аномалии', 'N/A')}")
        print(f"   Выручка: {row.get('Выручка (год), руб', 'N/A')}")
        print(f"   Затраты: {row.get('Затраты (год), руб', 'N/A')}")
        print(f"   Маржа (руб): {row.get('Маржа контракта (руб)', 'N/A')}")
        print(f"   Маржа (%): {row.get('Маржа контракта (%)', 'N/A')}")
        if 'ML score контракта' in row:
            print(f"   ML score: {row['ML score контракта']}")
    
    print(f"\n{'='*80}")
    print("--- V4 КОНТРАКТЫ ---")
    for idx, row in v4_df.iterrows():
        print(f"\n{idx+1}. Контракт: {row['Контракт']}")
        print(f"   Клиент: {row['Наименование клиента']}")
        print(f"   Сегмент: {row.get('Сегмент', 'N/A')}")
        print(f"   Стратегический: {row.get('Стратегический', 'N/A')}")
        print(f"   Причина аномалии: {row.get('Причина аномалии', 'N/A')}")
        print(f"   Выручка: {row.get('Выручка (год), руб', 'N/A')}")
        print(f"   Затраты: {row.get('Затраты (год), руб', 'N/A')}")
        print(f"   Маржа (руб): {row.get('Маржа контракта (руб)', 'N/A')}")
        print(f"   Маржа (%): {row.get('Маржа контракта (%)', 'N/A')}")
        if 'ML score контракта' in row:
            print(f"   ML score: {row['ML score контракта']}")
    
    # Сравнение общего контракта (17692)
    if len(common) > 0:
        print(f"\n{'='*80}")
        print("СРАВНЕНИЕ ОБЩЕГО КОНТРАКТА:")
        print('='*80)
        
        for contract in common:
            v3_row = v3_df[v3_df['Контракт'] == contract].iloc[0]
            v4_row = v4_df[v4_df['Контракт'] == contract].iloc[0]
            
            print(f"\nКонтракт: {contract}")
            print(f"  Клиент v3: {v3_row['Наименование клиента']}")
            print(f"  Клиент v4: {v4_row['Наименование клиента']}")
            print(f"  Идентичны: {v3_row['Наименование клиента'] == v4_row['Наименование клиента']}")
            
            print(f"\n  Причина аномалии v3: {v3_row.get('Причина аномалии', 'N/A')}")
            print(f"  Причина аномалии v4: {v4_row.get('Причина аномалии', 'N/A')}")
            print(f"  Идентичны: {v3_row.get('Причина аномалии') == v4_row.get('Причина аномалии')}")
            
            # Сравнение числовых значений
            for col in ['Выручка (год), руб', 'Затраты (год), руб', 'Маржа контракта (руб)', 'Маржа контракта (%)']:
                if col in v3_row and col in v4_row:
                    v3_val = v3_row[col]
                    v4_val = v4_row[col]
                    diff = abs(v3_val - v4_val) if pd.notna(v3_val) and pd.notna(v4_val) else None
                    print(f"\n  {col}:")
                    print(f"    v3: {v3_val}")
                    print(f"    v4: {v4_val}")
                    if diff is not None:
                        print(f"    Разница: {diff:.2f}")
                        print(f"    Идентичны: {diff < 0.01}")
    
    print(f"\n{'='*80}")
    print("ВЫВОД:")
    print('='*80)
    if len(only_v3) == 0 and len(only_v4) == 0:
        print("✅ Контракты ИДЕНТИЧНЫ")
    else:
        print("❌ Контракты РАЗЛИЧАЮТСЯ")
        print(f"   - Только в v3: {len(only_v3)} контрактов")
        print(f"   - Только в v4: {len(only_v4)} контрактов")
        print(f"   - Общих: {len(common)} контрактов")

if __name__ == '__main__':
    compare_sheet01()
