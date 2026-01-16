#!/usr/bin/env python3
"""Сравнение логики фильтрации между v3 и v4."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
V4_REPORT = Path('output/v2/telecom_analysis_20260116_214035.xlsx')

def compare_data_details():
    """Детальное сравнение данных в листах."""
    print("="*80)
    print("СРАВНЕНИЕ ЛОГИКИ ФИЛЬТРАЦИИ V3 И V4")
    print("="*80)
    
    sheets = {
        '01_Аномальные_контракты': 'Контракт',
        '02_Аномальные_каналы': 'Канал',
        '03_Фантомные_каналы': 'Канал',
        '04_Межрег_убыт_контракты': 'Контракт',
        '05_Межрег_убыт_каналы': 'Канал',
    }
    
    for sheet_name, key_col in sheets.items():
        print(f"\n{'='*80}")
        print(f"ЛИСТ: {sheet_name}")
        print('='*80)
        
        v3_df = pd.read_excel(V3_REPORT, sheet_name=sheet_name)
        v4_df = pd.read_excel(V4_REPORT, sheet_name=sheet_name)
        
        print(f"\nКоличество строк: v3={len(v3_df)}, v4={len(v4_df)}, разница={len(v4_df)-len(v3_df):+d}")
        
        # Сравнение уникальных значений ключевой колонки
        if key_col in v3_df.columns and key_col in v4_df.columns:
            v3_keys = set(v3_df[key_col].dropna().unique())
            v4_keys = set(v4_df[key_col].dropna().unique())
            
            only_v3 = v3_keys - v4_keys
            only_v4 = v4_keys - v3_keys
            common = v3_keys & v4_keys
            
            print(f"\nУникальные {key_col}:")
            print(f"  v3: {len(v3_keys)}")
            print(f"  v4: {len(v4_keys)}")
            print(f"  Общие: {len(common)}")
            print(f"  Только в v3: {len(only_v3)}")
            print(f"  Только в v4: {len(only_v4)}")
            
            if only_v3:
                print(f"\n  Примеры только в v3 (первые 5):")
                for item in list(only_v3)[:5]:
                    print(f"    - {item}")
            
            if only_v4:
                print(f"\n  Примеры только в v4 (первые 5):")
                for item in list(only_v4)[:5]:
                    print(f"    - {item}")
        
        # Сравнение первых строк для понимания различий
        if not v3_df.empty and not v4_df.empty:
            print(f"\nПервая строка v3:")
            print(f"  {key_col}: {v3_df.iloc[0][key_col]}")
            if 'Наименование клиента' in v3_df.columns:
                print(f"  Клиент: {v3_df.iloc[0]['Наименование клиента']}")
            
            print(f"\nПервая строка v4:")
            print(f"  {key_col}: {v4_df.iloc[0][key_col]}")
            if 'Наименование клиента' in v4_df.columns:
                print(f"  Клиент: {v4_df.iloc[0]['Наименование клиента']}")
    
    print(f"\n{'='*80}")
    print("ВЫВОДЫ:")
    print('='*80)
    print("Проверьте критерии фильтрации в SQL VIEW и Python коде.")
    print("Возможные причины расхождений:")
    print("1. Разные пороги для определения аномалий")
    print("2. Разные критерии для фантомных каналов (revenue == 0 vs revenue <= 0)")
    print("3. Разные критерии для межрегиональных каналов")
    print("4. Разная логика агрегации дубликатов")

if __name__ == '__main__':
    compare_data_details()
