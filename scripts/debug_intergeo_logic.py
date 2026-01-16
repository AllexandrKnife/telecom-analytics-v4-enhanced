#!/usr/bin/env python3
"""Отладка логики межрегиональности в v4."""
import duckdb
from pathlib import Path

DB_PATH = Path('output/v2/analysis_20260116_181512.duckdb')

def debug_logic():
    """Отладить логику определения межрегиональности."""
    print("Отладка логики межрегиональности/межфилиальности")
    print("="*80)
    
    con = duckdb.connect(str(DB_PATH))
    
    # Проверка: сколько убыточных каналов с revenue > 0 вообще есть?
    query_total = """
    SELECT COUNT(*) as total
    FROM raw_data
    WHERE "Маржа" < 0 AND "Выручка" > 0
    """
    
    total = con.execute(query_total).fetchdf()
    print(f"\nВсего убыточных каналов с revenue > 0: {total['total'].iloc[0]}")
    
    # Проверка: сколько из них имеют валидные регионы?
    query_regions = """
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN "Регион затрат" IS NOT NULL AND TRIM("Регион затрат") != '' AND TRIM("Регион затрат") != '-' THEN 1 ELSE 0 END) as valid_cost_region,
        SUM(CASE WHEN "Регион выручки" IS NOT NULL AND TRIM("Регион выручки") != '' AND TRIM("Регион выручки") != '-' THEN 1 ELSE 0 END) as valid_revenue_region,
        SUM(CASE WHEN 
            "Регион затрат" IS NOT NULL AND TRIM("Регион затрат") != '' AND TRIM("Регион затрат") != '-'
            AND "Регион выручки" IS NOT NULL AND TRIM("Регион выручки") != '' AND TRIM("Регион выручки") != '-'
        THEN 1 ELSE 0 END) as both_valid
    FROM raw_data
    WHERE "Маржа" < 0 AND "Выручка" > 0
    """
    
    regions = con.execute(query_regions).fetchdf()
    print("\nПроверка валидности регионов:")
    print(regions.to_string())
    
    # Проверка: сколько из них межрегиональные?
    query_inter = """
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN "Регион затрат" != "Регион выручки" THEN 1 ELSE 0 END) as different_regions,
        SUM(CASE WHEN 
            "Регион затрат" IS NOT NULL AND TRIM("Регион затрат") != '' AND TRIM("Регион затрат") != '-'
            AND "Регион выручки" IS NOT NULL AND TRIM("Регион выручки") != '' AND TRIM("Регион выручки") != '-'
            AND "Регион затрат" != "Регион выручки"
        THEN 1 ELSE 0 END) as valid_and_different
    FROM raw_data
    WHERE "Маржа" < 0 AND "Выручка" > 0
    """
    
    inter = con.execute(query_inter).fetchdf()
    print("\nПроверка межрегиональности:")
    print(inter.to_string())
    
    # Детальный список: примеры каналов с разными регионами
    query_examples = """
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
    WHERE "Маржа" < 0 AND "Выручка" > 0
        AND "Регион затрат" != "Регион выручки"
    LIMIT 15
    """
    
    examples = con.execute(query_examples).fetchdf()
    print(f"\n{'='*80}")
    print(f"ПРИМЕРЫ каналов с разными регионами ({len(examples)} из них):")
    print(f"{'='*80}")
    print(examples.to_string())
    
    # Проверка агрегированных данных в v_channels_enriched
    query_enriched = """
    SELECT 
        is_interregional,
        is_interbranch,
        COUNT(*) as cnt
    FROM v_channels_enriched
    WHERE total_margin < 0 AND total_revenue > 0
    GROUP BY is_interregional, is_interbranch
    """
    
    enriched = con.execute(query_enriched).fetchdf()
    print(f"\n{'='*80}")
    print("Агрегированные данные в v_channels_enriched:")
    print(f"{'='*80}")
    print(enriched.to_string())
    
    con.close()
    
    print(f"\n{'='*80}")
    print("ВЫВОДЫ:")
    print(f"{'='*80}")
    print("Проверьте, почему агрегация в v_channels_enriched даёт 0 межрегиональных каналов")
    print("Возможно, BOOL_OR не работает корректно с многострочными условиями")

if __name__ == '__main__':
    debug_logic()
