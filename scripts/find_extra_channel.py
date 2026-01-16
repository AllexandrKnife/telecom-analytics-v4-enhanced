#!/usr/bin/env python3
"""Найти лишний канал в листе 05 v4."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
V4_REPORT = Path('output/v2/telecom_analysis_20260116_195427.xlsx')

def find_extra_channel():
    """Найти лишний канал в v4."""
    print("Поиск лишнего канала в листе 05")
    print("="*80)
    
    # Читаем листы 05 из обоих отчётов
    v3 = pd.read_excel(V3_REPORT, sheet_name='05_Межрег_убыт_каналы')
    v4 = pd.read_excel(V4_REPORT, sheet_name='05_Межрег_убыт_каналы')
    
    print(f"\nv3: {len(v3)} каналов")
    print(f"v4: {len(v4)} каналов")
    
    # Создаём ключи для сравнения
    v3_keys = set(zip(v3['Контракт'], v3['Канал']))
    v4_keys = set(zip(v4['Контракт'], v4['Канал']))
    
    # Находим лишний канал в v4
    extra_in_v4 = v4_keys - v3_keys
    missing_in_v4 = v3_keys - v4_keys
    
    print("\n" + "="*80)
    print("ЛИШНИЕ КАНАЛЫ В v4 (отсутствуют в v3):")
    print("="*80)
    if extra_in_v4:
        for contract, channel in sorted(extra_in_v4):
            print(f"  {contract}/{channel}")
            
            # Показываем детали этого канала из v4
            row = v4[(v4['Контракт'] == contract) & (v4['Канал'] == channel)]
            if not row.empty:
                print(f"    Убыток: {row['Убыток канала (руб)'].iloc[0]:,.2f} руб")
                print(f"    Выручка: {row['Выручка по каналу (год), руб'].iloc[0]:,.2f} руб")
                print(f"    Затраты: {row['Затраты по каналу (год), руб'].iloc[0]:,.2f} руб")
                print(f"    Маржа: {row['Маржа канала (руб)'].iloc[0]:,.2f} руб")
                if 'Флаг_межрегиональный' in row.columns:
                    print(f"    Межрегиональный: {row['Флаг_межрегиональный'].iloc[0]}")
                if 'Флаг_межфилиальный' in row.columns:
                    print(f"    Межфилиальный: {row['Флаг_межфилиальный'].iloc[0]}")
    else:
        print("  Нет лишних каналов")
    
    print("\n" + "="*80)
    print("ОТСУТСТВУЮЩИЕ КАНАЛЫ В v4 (есть в v3):")
    print("="*80)
    if missing_in_v4:
        for contract, channel in sorted(missing_in_v4):
            print(f"  {contract}/{channel}")
            
            # Показываем детали этого канала из v3
            row = v3[(v3['Контракт'] == contract) & (v3['Канал'] == channel)]
            if not row.empty:
                print(f"    Убыток: {row['Убыток канала (руб)'].iloc[0]:,.2f} руб")
                print(f"    Выручка: {row['Выручка по каналу (год), руб'].iloc[0]:,.2f} руб")
                print(f"    Затраты: {row['Затраты по каналу (год), руб'].iloc[0]:,.2f} руб")
                print(f"    Маржа: {row['Маржа канала (руб)'].iloc[0]:,.2f} руб")
    else:
        print("  Все каналы из v3 присутствуют в v4")
    
    print("\n" + "="*80)
    print("ВЫВОД:")
    print("="*80)
    if extra_in_v4 and not missing_in_v4:
        print(f"v4 содержит {len(extra_in_v4)} лишний канал(ов), которых нет в v3")
        print("Нужно проверить критерии фильтрации для этих каналов")
    elif missing_in_v4 and not extra_in_v4:
        print(f"v4 не содержит {len(missing_in_v4)} канал(ов) из v3")
        print("Нужно проверить, почему эти каналы не попали в отчёт")
    elif extra_in_v4 and missing_in_v4:
        print(f"v4 содержит {len(extra_in_v4)} лишних и не содержит {len(missing_in_v4)} каналов из v3")
        print("Возможно, различия в критериях фильтрации")
    else:
        print("Наборы каналов идентичны, но возможно различие в порядке")

if __name__ == '__main__':
    find_extra_channel()
