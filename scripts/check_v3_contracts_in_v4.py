#!/usr/bin/env python3
"""Проверка контрактов из v3 в базе данных v4."""
import duckdb
from pathlib import Path

DB_PATH = Path('output/v2/analysis_20260116_115014.duckdb')

# Контракты из v3 листа 04
V3_CONTRACTS = ['DF329', 'HB201', 'SRV22000', 'SRV22300', 'U13GE', 'U50OD', 'U66AR', 'UD8R5', 'К-25-029']

def check_contracts():
    """Проверить контракты из v3 в БД v4."""
    print("Проверка контрактов из v3 в базе данных v4...")
    print("="*80)
    
    con = duckdb.connect(str(DB_PATH))
    
    for contract in V3_CONTRACTS:
        print(f"\nКонтракт: {contract}")
        print("-"*80)
        
        # Проверка в v_contracts_summary
        query = f"""
        SELECT 
            contract,
            cost_region,
            revenue_region,
            total_revenue,
            total_cost,
            total_margin,
            is_interregional
        FROM v_contracts_summary
        WHERE contract = '{contract}'
        """
        
        result = con.execute(query).fetchdf()
        
        if result.empty:
            print(f"  ❌ Контракт НЕ НАЙДЕН в v_contracts_summary")
        else:
            row = result.iloc[0]
            print(f"  ✅ Найден в БД:")
            print(f"    Регион затрат: {row['cost_region']}")
            print(f"    Регион выручки: {row['revenue_region']}")
            print(f"    Выручка: {row['total_revenue']:,.0f} руб")
            print(f"    Затраты: {row['total_cost']:,.0f} руб")
            print(f"    Маржа: {row['total_margin']:,.0f} руб")
            print(f"    Межрегиональный: {row['is_interregional']}")
            
            # Проверка критериев фильтрации
            is_interregional = row['is_interregional']
            has_revenue = row['total_revenue'] > 0
            is_loss = row['total_margin'] < 0
            
            print(f"\n  Критерии фильтрации:")
            print(f"    is_interregional: {is_interregional} {'✅' if is_interregional else '❌'}")
            print(f"    revenue > 0: {has_revenue} {'✅' if has_revenue else '❌'}")
            print(f"    margin < 0: {is_loss} {'✅' if is_loss else '❌'}")
            
            if is_interregional and has_revenue and is_loss:
                print(f"  ✅ ДОЛЖЕН быть в листе 04")
            else:
                print(f"  ❌ НЕ ДОЛЖЕН быть в листе 04")
                if not is_interregional:
                    print(f"     Причина: не межрегиональный")
                if not has_revenue:
                    print(f"     Причина: нулевая выручка (фантом)")
                if not is_loss:
                    print(f"     Причина: не убыточный")
    
    con.close()
    
    print(f"\n{'='*80}")
    print("ВЫВОДЫ:")
    print(f"{'='*80}")
    print("Проверьте, почему контракты из v3 не проходят фильтрацию в v4")

if __name__ == '__main__':
    check_contracts()
