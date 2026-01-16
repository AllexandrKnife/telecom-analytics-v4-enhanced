#!/usr/bin/env python3
"""Анализ межрегиональных/межфилиальных каналов в v4."""
import duckdb
from pathlib import Path

DB_PATH = Path('output/v2/analysis_20260116_180105.duckdb')

def analyze_intergeo():
    """Анализировать межрегиональные/межфилиальные каналы."""
    print("Анализ межрегиональных/межфилиальных убыточных каналов с revenue > 0")
    print("="*80)
    
    con = duckdb.connect(str(DB_PATH))
    
    # Все комбинации
    query = """
    SELECT 
        is_interregional,
        is_interbranch,
        (is_interregional OR is_interbranch) as is_inter_geo,
        COUNT(*) as cnt
    FROM v_channels_enriched
    WHERE total_margin < 0 AND total_revenue > 0
    GROUP BY is_interregional, is_interbranch
    ORDER BY cnt DESC
    """
    
    result = con.execute(query).fetchdf()
    print("\nВсе комбинации:")
    print(result.to_string())
    
    # Итого с фильтром (inter_reg OR inter_br)
    total_inter_geo = result[result['is_inter_geo']]['cnt'].sum()
    print(f"\nИтого каналов с (is_interregional OR is_interbranch): {total_inter_geo}")
    print(f"Эталон v3: 11 каналов")
    print(f"Расхождение: {total_inter_geo - 11} каналов")
    
    # Детальный список каналов
    query_detail = """
    SELECT 
        contract,
        channel,
        cost_region,
        cost_branch,
        revenue_region,
        revenue_branch,
        total_revenue,
        total_cost,
        total_margin,
        is_interregional,
        is_interbranch
    FROM v_channels_enriched
    WHERE total_margin < 0 AND total_revenue > 0
        AND (is_interregional OR is_interbranch)
    ORDER BY contract, channel
    """
    
    detail = con.execute(query_detail).fetchdf()
    print(f"\n{'='*80}")
    print(f"ДЕТАЛЬНЫЙ СПИСОК ({len(detail)} каналов):")
    print(f"{'='*80}")
    print(detail.to_string())
    
    # Проверка: может быть NULL в регионах/филиалах?
    query_nulls = """
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN cost_region IS NULL THEN 1 ELSE 0 END) as null_cost_region,
        SUM(CASE WHEN revenue_region IS NULL THEN 1 ELSE 0 END) as null_revenue_region,
        SUM(CASE WHEN cost_branch IS NULL THEN 1 ELSE 0 END) as null_cost_branch,
        SUM(CASE WHEN revenue_branch IS NULL THEN 1 ELSE 0 END) as null_revenue_branch
    FROM v_channels_enriched
    WHERE total_margin < 0 AND total_revenue > 0
    """
    
    nulls = con.execute(query_nulls).fetchdf()
    print(f"\n{'='*80}")
    print("ПРОВЕРКА NULL значений:")
    print(f"{'='*80}")
    print(nulls.to_string())
    
    con.close()
    
    print(f"\n{'='*80}")
    print("ВЫВОДЫ:")
    print(f"{'='*80}")
    print(f"v4 находит {total_inter_geo} каналов с (is_interregional OR is_interbranch)")
    print(f"v3 эталон имеет 11 каналов")
    
    if total_inter_geo < 11:
        print(f"\n⚠️ v4 находит МЕНЬШЕ каналов ({total_inter_geo} vs 11)")
        print("Возможные причины:")
        print("  1. NULL значения в регионах/филиалах не учитываются")
        print("  2. Различия в определении межрегиональности/межфилиальности")
        print("  3. v3 использует другие критерии фильтрации")
    elif total_inter_geo > 11:
        print(f"\n⚠️ v4 находит БОЛЬШЕ каналов ({total_inter_geo} vs 11)")
        print("Возможные причины:")
        print("  1. v3 применяет дополнительные фильтры")
        print("  2. Различия в агрегации данных")

if __name__ == '__main__':
    analyze_intergeo()
