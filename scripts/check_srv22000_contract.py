#!/usr/bin/env python3
"""Проверка контракта SRV22000 в v3 и v4."""
import pandas as pd
import duckdb
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
V4_DB = Path('output/v2/analysis_20260116_195427.duckdb')

def check_srv22000():
    """Проверить контракт SRV22000."""
    print("Проверка контракта SRV22000")
    print("="*80)
    
    # v3 эталон
    v3 = pd.read_excel(V3_REPORT, sheet_name='05_Межрег_убыт_каналы')
    v3_channels = v3[v3['Контракт'] == 'SRV22000']
    
    print(f"\nv3 эталон: {len(v3_channels)} каналов контракта SRV22000")
    if not v3_channels.empty:
        for idx, row in v3_channels.iterrows():
            print(f"  {row['Канал']}: Маржа={row['Маржа канала (руб)']:,.2f}, Выручка={row['Выручка по каналу (год), руб']:,.2f}")
    
    # v4 DuckDB
    con = duckdb.connect(str(V4_DB))
    
    query = """
    SELECT 
        contract,
        channel,
        total_revenue,
        total_cost,
        total_margin,
        is_interregional,
        is_interbranch
    FROM v_channels_enriched
    WHERE contract = 'SRV22000'
        AND total_margin < 0
        AND (is_interregional OR is_interbranch)
    ORDER BY total_margin
    """
    
    v4_channels = con.execute(query).fetchdf()
    
    print(f"\nv4 (убыточные межгео): {len(v4_channels)} каналов контракта SRV22000")
    if not v4_channels.empty:
        for idx, row in v4_channels.iterrows():
            print(f"  {row['channel']}: Маржа={row['total_margin']:,.2f}, Выручка={row['total_revenue']:,.2f}")
    
    # Все каналы контракта в v4
    query_all = """
    SELECT 
        contract,
        channel,
        total_revenue,
        total_cost,
        total_margin,
        is_interregional,
        is_interbranch
    FROM v_channels_enriched
    WHERE contract = 'SRV22000'
    ORDER BY total_margin
    """
    
    all_v4_channels = con.execute(query_all).fetchdf()
    
    print(f"\nv4 (ВСЕ каналы): {len(all_v4_channels)} каналов контракта SRV22000")
    if not all_v4_channels.empty:
        print(all_v4_channels[['channel', 'total_revenue', 'total_margin', 'is_interregional', 'is_interbranch']].to_string(index=False))
    
    con.close()
    
    print(f"\n{'='*80}")
    print("ВЫВОД:")
    print('='*80)
    print("v3 содержит канал LLK35189, v4 содержит канал LLK61166")
    print("Это разные каналы одного контракта!")
    print("Нужно проверить, почему v3 и v4 выбирают разные каналы.")

if __name__ == '__main__':
    check_srv22000()
