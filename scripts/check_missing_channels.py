#!/usr/bin/env python3
"""Проверка маржи каналов, отсутствующих в v4."""
import duckdb
from pathlib import Path

DB_PATH = Path('output/v2/analysis_20260116_185322.duckdb')

def check_missing():
    """Проверить маржу отсутствующих каналов."""
    print("Проверка каналов из v3, отсутствующих в v4")
    print("="*80)
    
    missing_channels = [
        'DF329/LLK74100',
        'HB201/LCL322',
        'U13GE/LLK83743',
        'U13GE/LLK85202',
        'U50OD/LLK84425',
        'U50OD/LLK84426',
        'U66AR/LLK68815',
        'UD8R5/LLK83732'
    ]
    
    con = duckdb.connect(str(DB_PATH))
    
    for ch in missing_channels:
        contract, channel = ch.split('/')
        
        query = f"""
        SELECT 
            contract,
            channel,
            total_margin,
            is_interregional,
            is_interbranch,
            cost_region,
            revenue_region
        FROM v_channels_enriched
        WHERE contract = '{contract}' AND channel = '{channel}'
        """
        
        result = con.execute(query).fetchdf()
        
        if result.empty:
            print(f"\n❌ {ch}: НЕ НАЙДЕН в v4!")
        else:
            margin = result['total_margin'].iloc[0]
            inter_reg = result['is_interregional'].iloc[0]
            inter_br = result['is_interbranch'].iloc[0]
            cost_reg = result['cost_region'].iloc[0]
            rev_reg = result['revenue_region'].iloc[0]
            
            status = "✅ УБЫТОЧНЫЙ" if margin < 0 else "⚠️ ПРИБЫЛЬНЫЙ"
            print(f"\n{status} {ch}:")
            print(f"  Маржа: {margin:,.2f} руб")
            print(f"  Межрегиональный: {inter_reg}, Межфилиальный: {inter_br}")
            print(f"  Регионы: {cost_reg} → {rev_reg}")
    
    con.close()
    
    print(f"\n{'='*80}")
    print("ВЫВОД:")
    print("Если каналы ПРИБЫЛЬНЫЕ, то v3 НЕ должен включать их в лист убыточных каналов!")
    print("Возможно, v3 использует другие критерии или данные отличаются.")

if __name__ == '__main__':
    check_missing()
