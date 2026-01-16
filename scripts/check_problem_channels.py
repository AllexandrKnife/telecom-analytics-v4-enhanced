#!/usr/bin/env python3
"""Проверка проблемных каналов в DuckDB."""
import duckdb
from pathlib import Path

DB_PATH = Path('output/v2/analysis_20260116_195427.duckdb')

def check_channels():
    """Проверить проблемные каналы."""
    print("Проверка проблемных каналов в v4")
    print("="*80)
    
    con = duckdb.connect(str(DB_PATH))
    
    # Каналы для проверки
    channels_to_check = [
        ('К-25-029', 'LLK61980', 'Отсутствует в v4, есть в v3'),
        ('SRV22000', 'LLK61166', 'Лишний в v4, нет в v3'),
        ('SRV23102', 'LCL6752', 'Лишний в v4, нет в v3'),
    ]
    
    for contract, channel, note in channels_to_check:
        print(f"\n{'='*80}")
        print(f"Канал {contract}/{channel}")
        print(f"Примечание: {note}")
        print('='*80)
        
        query = f"""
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
        WHERE contract = '{contract}' AND channel = '{channel}'
        """
        
        result = con.execute(query).fetchdf()
        
        if result.empty:
            print(f"❌ НЕ НАЙДЕН в v_channels_enriched")
            
            # Проверяем в raw_data
            query_raw = f"""
            SELECT 
                "Контракт",
                "Канал",
                "Выручка",
                "Затраты",
                "Регион затрат",
                "Регион выручки",
                "Филиал затрат",
                "Филиал выручки"
            FROM raw_data
            WHERE "Контракт" = '{contract}' AND "Канал" = '{channel}'
            """
            
            raw = con.execute(query_raw).fetchdf()
            if not raw.empty:
                print(f"✅ Найден в raw_data ({len(raw)} строк)")
                print(raw.to_string(index=False))
            else:
                print("❌ НЕ НАЙДЕН даже в raw_data!")
        else:
            print("✅ Найден в v_channels_enriched:")
            print(result.to_string(index=False))
            
            # Проверяем критерии фильтрации
            margin = result['total_margin'].iloc[0]
            is_inter_reg = result['is_interregional'].iloc[0]
            is_inter_br = result['is_interbranch'].iloc[0]
            
            print(f"\nКритерии фильтрации:")
            print(f"  Убыточный (margin < 0): {margin < 0} (margin = {margin:,.2f})")
            print(f"  Межрегиональный: {is_inter_reg}")
            print(f"  Межфилиальный: {is_inter_br}")
            print(f"  Межгео (inter_reg OR inter_br): {is_inter_reg or is_inter_br}")
            
            should_be_in_report = (margin < 0) and (is_inter_reg or is_inter_br)
            print(f"\nДолжен быть в отчёте: {should_be_in_report}")
    
    con.close()
    
    print(f"\n{'='*80}")
    print("ВЫВОДЫ:")
    print('='*80)
    print("Проверяем, почему К-25-029/LLK61980 отсутствует в v4,")
    print("и почему SRV22000/LLK61166 и SRV23102/LCL6752 присутствуют.")

if __name__ == '__main__':
    check_channels()
