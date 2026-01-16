#!/usr/bin/env python3
"""Проверка регионов в raw_data для понимания логики v3."""
import duckdb
from pathlib import Path

DB_PATH = Path('output/v2/analysis_20260116_184553.duckdb')

def check_raw_regions():
    """Проверить регионы в raw_data."""
    print("Проверка регионов в raw_data для убыточных каналов с revenue > 0")
    print("="*80)
    
    con = duckdb.connect(str(DB_PATH))
    
    # Проверка: сколько строк в raw_data для убыточных каналов?
    query = """
    SELECT 
        "Контракт",
        "Канал",
        COUNT(*) as row_count,
        SUM("Выручка") as total_revenue,
        SUM("Затраты") as total_cost,
        SUM("Маржа") as total_margin,
        COUNT(DISTINCT "Регион затрат") as distinct_cost_regions,
        COUNT(DISTINCT "Регион выручки") as distinct_revenue_regions,
        STRING_AGG(DISTINCT "Регион затрат", ', ') as cost_regions,
        STRING_AGG(DISTINCT "Регион выручки", ', ') as revenue_regions
    FROM raw_data
    WHERE "Маржа" < 0 AND "Выручка" > 0
    GROUP BY "Контракт", "Канал"
    HAVING SUM("Маржа") < 0 AND SUM("Выручка") > 0
    ORDER BY total_margin
    LIMIT 20
    """
    
    result = con.execute(query).fetchdf()
    print(f"\nТоп-20 убыточных каналов с revenue > 0:")
    print(result.to_string())
    
    # Проверка: есть ли каналы с разными регионами в разных строках?
    query2 = """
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
    WHERE "Контракт" IN (
        SELECT "Контракт"
        FROM raw_data
        WHERE "Маржа" < 0 AND "Выручка" > 0
        GROUP BY "Контракт"
        HAVING SUM("Маржа") < 0 AND SUM("Выручка") > 0
        LIMIT 5
    )
    ORDER BY "Контракт", "Канал", "date_calendar"
    """
    
    detail = con.execute(query2).fetchdf()
    print(f"\n{'='*80}")
    print(f"ДЕТАЛЬНЫЕ СТРОКИ для первых 5 контрактов:")
    print(f"{'='*80}")
    print(detail.to_string())
    
    # Проверка: какие регионы считаются валидными?
    query3 = """
    SELECT 
        "Регион затрат",
        "Регион выручки",
        COUNT(*) as cnt,
        SUM(CASE WHEN "Маржа" < 0 AND "Выручка" > 0 THEN 1 ELSE 0 END) as loss_with_revenue
    FROM raw_data
    GROUP BY "Регион затрат", "Регион выручки"
    HAVING SUM(CASE WHEN "Маржа" < 0 AND "Выручка" > 0 THEN 1 ELSE 0 END) > 0
    ORDER BY loss_with_revenue DESC
    LIMIT 20
    """
    
    regions = con.execute(query3).fetchdf()
    print(f"\n{'='*80}")
    print("Комбинации регионов для убыточных каналов с revenue > 0:")
    print(f"{'='*80}")
    print(regions.to_string())
    
    con.close()
    
    print(f"\n{'='*80}")
    print("ВЫВОДЫ:")
    print(f"{'='*80}")
    print("Если в raw_data для одного канала есть строки с разными регионами,")
    print("то v3 может использовать ЛЮБУЮ из них для определения межрегиональности.")
    print("v4 использует ANY_VALUE(), который может выбрать '-', даже если есть валидные регионы.")

if __name__ == '__main__':
    check_raw_regions()
