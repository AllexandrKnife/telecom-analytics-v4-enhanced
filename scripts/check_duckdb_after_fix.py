#!/usr/bin/env python3
"""Проверка данных в DuckDB после исправления маппинга колонок."""
import duckdb
from pathlib import Path

DB_PATH = Path('output/v2/analysis_20260116_194958.duckdb')

def check_duckdb():
    """Проверить данные в DuckDB."""
    print("Проверка данных в DuckDB после исправления")
    print("="*80)
    
    con = duckdb.connect(str(DB_PATH))
    
    # Проверяем канал DF329/LLK74100
    query = """
    SELECT 
        "Контракт",
        "Канал",
        "Выручка",
        "Затраты",
        "Маржа"
    FROM raw_data
    WHERE "Контракт" = 'DF329' AND "Канал" = 'LLK74100'
    """
    
    result = con.execute(query).fetchdf()
    
    print("\nКанал DF329/LLK74100 в raw_data:")
    print(result.to_string(index=False))
    
    if not result.empty:
        revenue = result['Выручка'].iloc[0]
        cost = result['Затраты'].iloc[0]
        margin = result['Маржа'].iloc[0]
        
        print(f"\nЗначения:")
        print(f"  Выручка: {revenue:,.2f} руб")
        print(f"  Затраты: {cost:,.2f} руб")
        print(f"  Маржа: {margin:,.2f} руб")
        
        print("\n" + "="*80)
        print("ОЖИДАЕМЫЕ ЗНАЧЕНИЯ (после исправления):")
        print("="*80)
        print("  Выручка: 1,500.00 руб (из 'Выручка по сервису')")
        print("  Затраты: 2,359,352.61 руб (из 'Затраты по контракту')")
        print("  Маржа: -2,357,852.61 руб")
        
        if abs(revenue - 1500.0) < 1:
            print("\n✅ Выручка ПРАВИЛЬНАЯ! Маппинг работает.")
        else:
            print(f"\n❌ Выручка НЕПРАВИЛЬНАЯ! Ожидалось 1,500, получено {revenue:,.2f}")
            print("Маппинг НЕ применился. Нужно пересоздать БД.")
    
    # Проверяем v_channels_enriched
    query2 = """
    SELECT 
        contract,
        channel,
        total_revenue,
        total_cost,
        total_margin,
        is_interregional,
        is_interbranch
    FROM v_channels_enriched
    WHERE contract = 'DF329' AND channel = 'LLK74100'
    """
    
    result2 = con.execute(query2).fetchdf()
    
    print("\n" + "="*80)
    print("Канал DF329/LLK74100 в v_channels_enriched:")
    print("="*80)
    print(result2.to_string(index=False))
    
    con.close()

if __name__ == '__main__':
    check_duckdb()
