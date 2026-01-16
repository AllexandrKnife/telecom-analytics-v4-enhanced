#!/usr/bin/env python3
"""Проверка каналов в v3 эталоне."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')

def check_v3_channels():
    """Проверить каналы в v3 эталоне."""
    print("Проверка каналов в v3 эталоне (лист 05)")
    print("="*80)
    
    v3 = pd.read_excel(V3_REPORT, sheet_name='05_Межрег_убыт_каналы')
    
    print(f"\nВсего каналов в v3: {len(v3)}")
    
    channels_to_check = [
        ('К-25-029', 'LLK61980'),
        ('SRV22000', 'LLK61166'),
        ('SRV23102', 'LCL6752'),
    ]
    
    for contract, channel in channels_to_check:
        print(f"\n{'='*80}")
        print(f"Канал {contract}/{channel}")
        print('='*80)
        
        row = v3[(v3['Контракт'] == contract) & (v3['Канал'] == channel)]
        
        if not row.empty:
            print("✅ НАЙДЕН в v3")
            
            # Показываем ключевые поля
            if 'Убыток канала (руб)' in row.columns:
                print(f"  Убыток: {row['Убыток канала (руб)'].iloc[0]:,.2f} руб")
            if 'Выручка по каналу (год), руб' in row.columns:
                print(f"  Выручка: {row['Выручка по каналу (год), руб'].iloc[0]:,.2f} руб")
            if 'Затраты по каналу (год), руб' in row.columns:
                print(f"  Затраты: {row['Затраты по каналу (год), руб'].iloc[0]:,.2f} руб")
            if 'Маржа канала (руб)' in row.columns:
                print(f"  Маржа: {row['Маржа канала (руб)'].iloc[0]:,.2f} руб")
            
            # Флаги
            if 'Флаг_межрегиональный' in row.columns:
                print(f"  Межрегиональный: {row['Флаг_межрегиональный'].iloc[0]}")
            if 'Флаг_межфилиальный' in row.columns:
                print(f"  Межфилиальный: {row['Флаг_межфилиальный'].iloc[0]}")
            
            # Регионы
            if 'Регион затрат' in row.columns:
                print(f"  Регион затрат: {row['Регион затрат'].iloc[0]}")
            if 'Регион выручки' in row.columns:
                print(f"  Регион выручки: {row['Регион выручки'].iloc[0]}")
            if 'Филиал затрат' in row.columns:
                print(f"  Филиал затрат: {row['Филиал затрат'].iloc[0]}")
            if 'Филиал выручки' in row.columns:
                print(f"  Филиал выручки: {row['Филиал выручки'].iloc[0]}")
        else:
            print("❌ НЕ НАЙДЕН в v3")
    
    print(f"\n{'='*80}")
    print("СПИСОК ВСЕХ КАНАЛОВ В v3:")
    print('='*80)
    print(v3[['Контракт', 'Канал']].to_string(index=False))

if __name__ == '__main__':
    check_v3_channels()
