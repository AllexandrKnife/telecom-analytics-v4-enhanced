#!/usr/bin/env python3
"""Проверка приоритета выбора региона для канала SRV23102/LCL6752."""
import pandas as pd
from pathlib import Path

EXCEL_FILE = Path('input/test_13_Россия_01_11_25.xlsx')

def check_region_priority():
    """Проверить приоритет выбора региона."""
    print("Проверка приоритета выбора региона для SRV23102/LCL6752")
    print("="*80)
    
    df = pd.read_excel(EXCEL_FILE)
    srv = df[(df['Контракт'] == 'SRV23102') & (df['Канал'] == 'LCL6752')]
    
    print(f"\nВсего строк: {len(srv)}")
    print("\nВсе строки:")
    print(srv[['Регион затрат', 'Регион выручки', 'Филиал затрат', 'Филиал выручки', 'Выручка по сервису']].to_string(index=False))
    
    # Метод 1: Приоритетный выбор (текущий v4)
    print("\n" + "="*80)
    print("МЕТОД 1: Приоритетный выбор (текущий v4)")
    print("="*80)
    
    valid_regions = srv[srv['Регион выручки'].notna() & (srv['Регион выручки'] != '-') & (srv['Регион выручки'] != '')]
    if not valid_regions.empty:
        region_v4 = valid_regions['Регион выручки'].max()  # MAX выбирает алфавитно последний
        print(f"Регион выручки (MAX): {region_v4}")
    
    # Метод 2: По максимальной выручке
    print("\n" + "="*80)
    print("МЕТОД 2: По максимальной выручке")
    print("="*80)
    
    # Фильтруем строки с положительной выручкой
    with_revenue = srv[srv['Выручка по сервису'] > 0]
    if not with_revenue.empty:
        max_rev_idx = with_revenue['Выручка по сервису'].idxmax()
        max_rev_row = srv.loc[max_rev_idx]
        print(f"Строка с максимальной выручкой:")
        print(f"  Регион выручки: {max_rev_row['Регион выручки']}")
        print(f"  Филиал выручки: {max_rev_row['Филиал выручки']}")
        print(f"  Выручка: {max_rev_row['Выручка по сервису']:,.2f}")
        
        # Проверяем межрегиональность
        cost_region = max_rev_row['Регион затрат']
        rev_region = max_rev_row['Регион выручки']
        
        is_interreg = (cost_region not in [None, '', '-'] and 
                      rev_region not in [None, '', '-'] and 
                      cost_region != rev_region)
        
        print(f"\n  Регион затрат: {cost_region}")
        print(f"  Регион выручки: {rev_region}")
        print(f"  Межрегиональный: {is_interreg}")
    
    # Метод 3: FIRST (первая валидная строка)
    print("\n" + "="*80)
    print("МЕТОД 3: FIRST (первая валидная строка)")
    print("="*80)
    
    if not valid_regions.empty:
        region_first = valid_regions['Регион выручки'].iloc[0]
        print(f"Регион выручки (FIRST): {region_first}")
    
    print("\n" + "="*80)
    print("ВЫВОД:")
    print("="*80)
    print("Если v3 использует метод 2 (по максимальной выручке),")
    print("то регион будет 'Центр', и канал будет межрегиональным (ШК ≠ Центр).")
    print("\nЕсли v3 фильтрует строки с нулевой выручкой перед агрегацией,")
    print("то останутся только 2 строки с выручкой > 0:")
    print("  - Москва (4,750 руб)")
    print("  - Центр (8,474 руб)")
    print("И MAX выберет 'Центр', что даст межрегиональность.")
    print("\nПроблема в другом — нужно проверить, как v3 определяет межрегиональность.")

if __name__ == '__main__':
    check_region_priority()
