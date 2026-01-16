#!/usr/bin/env python3
"""Сравнение каналов из эталонного отчёта v3 с данными v4."""
import pandas as pd
import duckdb
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
V4_DB = Path('output/v2/analysis_20260116_184833.duckdb')

def compare_channels():
    """Сравнить каналы из v3 с v4."""
    print("Сравнение межрегиональных каналов v3 vs v4")
    print("="*80)
    
    # Читаем лист 05 из эталонного отчёта v3
    v3_sheet05 = pd.read_excel(V3_REPORT, sheet_name='05_Межрег_убыт_каналы')
    print(f"\nЭталон v3 (лист 05): {len(v3_sheet05)} каналов")
    print("\nКолонки v3:")
    print(v3_sheet05.columns.tolist())
    
    # Извлекаем контракты и каналы из v3
    if 'Контракт' in v3_sheet05.columns and 'Канал' in v3_sheet05.columns:
        v3_channels = v3_sheet05[['Контракт', 'Канал']].copy()
        print(f"\nКаналы из v3 эталона:")
        print(v3_channels.to_string(index=False))
        
        # Проверяем эти каналы в v4
        con = duckdb.connect(str(V4_DB))
        
        for idx, row in v3_channels.iterrows():
            contract = row['Контракт']
            channel = row['Канал']
            
            query = f"""
            SELECT 
                contract,
                channel,
                cost_region,
                revenue_region,
                cost_branch,
                revenue_branch,
                is_interregional,
                is_interbranch,
                total_revenue,
                total_cost,
                total_margin
            FROM v_channels_enriched
            WHERE contract = '{contract}' AND channel = '{channel}'
            """
            
            result = con.execute(query).fetchdf()
            
            if result.empty:
                print(f"\n❌ Канал {contract}/{channel} НЕ НАЙДЕН в v4!")
            else:
                print(f"\n✅ Канал {contract}/{channel} найден в v4:")
                print(result.to_string(index=False))
                
                # Проверяем raw_data для этого канала
                query_raw = f"""
                SELECT 
                    "Контракт",
                    "Канал",
                    "Регион затрат",
                    "Регион выручки",
                    "Филиал затрат",
                    "Филиал выручки",
                    "Выручка",
                    "Затраты",
                    "Маржа"
                FROM raw_data
                WHERE "Контракт" = '{contract}' AND "Канал" = '{channel}'
                """
                
                raw = con.execute(query_raw).fetchdf()
                print(f"  Raw data ({len(raw)} строк):")
                print(raw.to_string(index=False))
        
        con.close()
    else:
        print("⚠️ Колонки 'Контракт' или 'Канал' не найдены в эталоне v3")
        print(f"Доступные колонки: {v3_sheet05.columns.tolist()}")

if __name__ == '__main__':
    compare_channels()
