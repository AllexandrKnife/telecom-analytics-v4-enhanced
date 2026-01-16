#!/usr/bin/env python3
"""Финальный анализ проблемы с контрактом SRV23102."""
import pandas as pd
from pathlib import Path

EXCEL_FILE = Path('input/test_13_Россия_01_11_25.xlsx')
V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')

def final_analysis():
    """Финальный анализ."""
    print("ФИНАЛЬНЫЙ АНАЛИЗ: Почему SRV23102/LCL6752 отсутствует в v3")
    print("="*80)
    
    # Читаем исходный Excel
    df = pd.read_excel(EXCEL_FILE)
    
    # Проверяем оба проблемных контракта
    for contract in ['SRV22000', 'SRV23102']:
        print(f"\n{'='*80}")
        print(f"Контракт: {contract}")
        print('='*80)
        
        contract_data = df[df['Контракт'] == contract]
        print(f"Всего строк: {len(contract_data)}")
        
        channels = contract_data['Канал'].unique()
        print(f"Каналов: {len(channels)}")
        
        for channel in sorted(channels):
            ch_data = contract_data[contract_data['Канал'] == channel]
            rev = ch_data['Выручка по сервису'].sum()
            cost = ch_data['Затраты по контракту'].sum()
            margin = rev - cost
            
            # Проверяем регионы
            regions_cost = ch_data['Регион затрат'].unique()
            regions_rev = ch_data['Регион выручки'].unique()
            
            print(f"\n  Канал {channel}:")
            print(f"    Строк: {len(ch_data)}")
            print(f"    Выручка: {rev:,.2f}")
            print(f"    Затраты: {cost:,.2f}")
            print(f"    Маржа: {margin:,.2f}")
            print(f"    Регионы затрат: {list(regions_cost)}")
            print(f"    Регионы выручки: {list(regions_rev)}")
    
    # Проверяем v3 эталон
    print(f"\n{'='*80}")
    print("В v3 эталоне (лист 05):")
    print('='*80)
    
    v3 = pd.read_excel(V3_REPORT, sheet_name='05_Межрег_убыт_каналы')
    
    for contract in ['SRV22000', 'SRV23102']:
        v3_contract = v3[v3['Контракт'] == contract]
        print(f"\n{contract}: {len(v3_contract)} каналов")
        if not v3_contract.empty:
            for _, row in v3_contract.iterrows():
                print(f"  {row['Канал']}: Маржа={row['Маржа канала (руб)']:,.2f}")
    
    print(f"\n{'='*80}")
    print("ИТОГОВЫЙ ВЫВОД:")
    print('='*80)
    print("\nКонтракт SRV22000:")
    print("  v3: канал LLK35189 (убыток 219 млн)")
    print("  v4: каналы LLK35189 + LLK61166 (убыток 219 млн + 1.77 млрд)")
    print("\nКонтракт SRV23102:")
    print("  v3: НЕТ каналов")
    print("  v4: канал LCL6752 (убыток 49.4 млн)")
    print("\nГипотеза: v3 и v4 используют РАЗНЫЕ входные файлы.")
    print("Файл 'test_13_Россия_01_11_25.xlsx' — это НЕ тот файл,")
    print("который использовался для генерации v3 эталона.")

if __name__ == '__main__':
    final_analysis()
