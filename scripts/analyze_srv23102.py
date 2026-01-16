#!/usr/bin/env python3
"""Анализ контракта SRV23102 и канала LCL6752."""
import pandas as pd
import duckdb
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
V4_DB = Path('output/v2/analysis_20260116_201450.duckdb')
EXCEL_FILE = Path('input/test_13_Россия_01_11_25.xlsx')

def analyze_srv23102():
    """Анализ контракта SRV23102."""
    print("Анализ контракта SRV23102 и канала LCL6752")
    print("="*80)
    
    # Проверяем в исходном Excel
    df = pd.read_excel(EXCEL_FILE)
    srv_data = df[df['Контракт'] == 'SRV23102']
    
    print(f"\nВ исходном Excel: {len(srv_data)} строк для контракта SRV23102")
    
    if not srv_data.empty:
        print("\nКаналы контракта SRV23102:")
        for channel in srv_data['Канал'].unique():
            ch_data = srv_data[srv_data['Канал'] == channel]
            revenue = ch_data['Выручка по сервису'].sum()
            cost = ch_data['Затраты по контракту'].sum()
            margin = revenue - cost
            
            print(f"\n  Канал {channel}:")
            print(f"    Строк: {len(ch_data)}")
            print(f"    Выручка: {revenue:,.2f} руб")
            print(f"    Затраты: {cost:,.2f} руб")
            print(f"    Маржа: {margin:,.2f} руб")
            print(f"    Убыточный: {'ДА' if margin < 0 else 'НЕТ'}")
            
            # Регионы
            if not ch_data.empty:
                print(f"    Регион затрат: {ch_data['Регион затрат'].iloc[0]}")
                print(f"    Регион выручки: {ch_data['Регион выручки'].iloc[0]}")
                print(f"    Филиал затрат: {ch_data['Филиал затрат'].iloc[0]}")
                print(f"    Филиал выручки: {ch_data['Филиал выручки'].iloc[0]}")
    
    # Проверяем в v4 DuckDB
    print("\n" + "="*80)
    print("В v4 DuckDB:")
    print("="*80)
    
    con = duckdb.connect(str(V4_DB))
    
    query = """
    SELECT 
        contract,
        channel,
        total_revenue,
        total_cost,
        total_margin,
        is_interregional,
        is_interbranch,
        cost_region,
        revenue_region,
        cost_branch,
        revenue_branch
    FROM v_channels_enriched
    WHERE contract = 'SRV23102'
    ORDER BY channel
    """
    
    v4_channels = con.execute(query).fetchdf()
    
    if not v4_channels.empty:
        print(f"\nКаналов в v4: {len(v4_channels)}")
        print(v4_channels.to_string(index=False))
    else:
        print("\nКонтракт SRV23102 НЕ НАЙДЕН в v4")
    
    # Проверяем в v3 отчетах
    print("\n" + "="*80)
    print("В v3 эталоне:")
    print("="*80)
    
    # Лист 05
    v3_sheet05 = pd.read_excel(V3_REPORT, sheet_name='05_Межрег_убыт_каналы')
    srv_in_v3 = v3_sheet05[v3_sheet05['Контракт'] == 'SRV23102']
    
    print(f"\nЛист 05 (каналы): {len(srv_in_v3)} каналов")
    if not srv_in_v3.empty:
        print(srv_in_v3[['Контракт', 'Канал', 'Маржа канала (руб)']].to_string(index=False))
    else:
        print("Контракт SRV23102 ОТСУТСТВУЕТ в листе 05 v3")
    
    # Лист 04
    v3_sheet04 = pd.read_excel(V3_REPORT, sheet_name='04_Межрег_убыт_контракты')
    srv_in_v3_04 = v3_sheet04[v3_sheet04['Контракт'] == 'SRV23102']
    
    print(f"\nЛист 04 (контракты): {len(srv_in_v3_04)} контрактов")
    if not srv_in_v3_04.empty:
        print(srv_in_v3_04[['Контракт', 'Маржа контракта (руб)']].to_string(index=False))
    else:
        print("Контракт SRV23102 ОТСУТСТВУЕТ в листе 04 v3")
    
    con.close()
    
    print("\n" + "="*80)
    print("ВЫВОД:")
    print("="*80)
    print("Нужно понять, почему v3 исключает этот контракт/канал из отчета.")

if __name__ == '__main__':
    analyze_srv23102()
