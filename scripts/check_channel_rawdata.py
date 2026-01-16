#!/usr/bin/env python3
"""Проверка raw_data для проблемного канала."""
import duckdb
from pathlib import Path

DB_PATH = Path('output/v2/analysis_20260116_185322.duckdb')

def check_rawdata():
    """Проверить raw_data для канала DF329/LLK74100."""
    print("Проверка raw_data для канала DF329/LLK74100")
    print("="*80)
    
    con = duckdb.connect(str(DB_PATH))
    
    query = """
    SELECT 
        "Контракт",
        "Канал",
        "date_calendar",
        "Выручка",
        "Затраты",
        "Маржа"
    FROM raw_data
    WHERE "Контракт" = 'DF329' AND "Канал" = 'LLK74100'
    ORDER BY "date_calendar"
    """
    
    result = con.execute(query).fetchdf()
    
    print(f"\nКанал DF329/LLK74100 в raw_data ({len(result)} строк):")
    print(result.to_string(index=False))
    
    print(f"\n{'='*80}")
    print("СУММЫ:")
    print(f"{'='*80}")
    print(f"Выручка: {result['Выручка'].sum():,.2f} руб")
    print(f"Затраты: {result['Затраты'].sum():,.2f} руб")
    print(f"Маржа: {result['Маржа'].sum():,.2f} руб")
    
    print(f"\n{'='*80}")
    print("СРАВНЕНИЕ С v3 И v4:")
    print(f"{'='*80}")
    print(f"v3 эталон: Выручка=1,500, Затраты=2,359,353, Маржа=-2,357,853")
    print(f"v4 (v_channels_enriched): Выручка=3,314,182, Затраты=2,359,353, Маржа=+954,829")
    print(f"raw_data (сумма): Выручка={result['Выручка'].sum():,.2f}, Затраты={result['Затраты'].sum():,.2f}, Маржа={result['Маржа'].sum():,.2f}")
    
    print(f"\n{'='*80}")
    print("ВЫВОД:")
    print(f"{'='*80}")
    if result['Выручка'].sum() == 3314181.59:
        print("✅ v4 правильно суммирует выручку из raw_data (годовая сумма)")
        print("⚠️ v3 использует ДРУГУЮ логику — возможно, только один месяц или другой источник")
    else:
        print("❌ Несоответствие между raw_data и v4!")
    
    con.close()

if __name__ == '__main__':
    check_rawdata()
