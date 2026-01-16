#!/usr/bin/env python3
"""Детальное сравнение структуры и содержания отчётов v3 и v4."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
V4_REPORT = Path('output/v2/telecom_analysis_20260116_210603.xlsx')

def compare_sheets():
    """Детальное сравнение всех листов."""
    print("="*80)
    print("ДЕТАЛЬНОЕ СРАВНЕНИЕ ОТЧЁТОВ V3 И V4")
    print("="*80)
    
    v3_xl = pd.ExcelFile(V3_REPORT)
    v4_xl = pd.ExcelFile(V4_REPORT)
    
    all_sheets = set(v3_xl.sheet_names) | set(v4_xl.sheet_names)
    
    for sheet_name in sorted(all_sheets):
        print(f"\n{'='*80}")
        print(f"ЛИСТ: {sheet_name}")
        print('='*80)
        
        if sheet_name not in v3_xl.sheet_names:
            print("❌ ОТСУТСТВУЕТ В V3")
            continue
        if sheet_name not in v4_xl.sheet_names:
            print("❌ ОТСУТСТВУЕТ В V4")
            continue
        
        v3_df = pd.read_excel(V3_REPORT, sheet_name=sheet_name)
        v4_df = pd.read_excel(V4_REPORT, sheet_name=sheet_name)
        
        print(f"\nРазмер:")
        print(f"  v3: {len(v3_df)} строк × {len(v3_df.columns)} колонок")
        print(f"  v4: {len(v4_df)} строк × {len(v4_df.columns)} колонок")
        
        if len(v3_df) != len(v4_df):
            print(f"  ❌ РАСХОЖДЕНИЕ: {len(v4_df) - len(v3_df):+d} строк")
        else:
            print("  ✅ Количество строк совпадает")
        
        if len(v3_df.columns) != len(v4_df.columns):
            print(f"  ❌ РАСХОЖДЕНИЕ: {len(v4_df.columns) - len(v3_df.columns):+d} колонок")
        else:
            print("  ✅ Количество колонок совпадает")
        
        print(f"\nКолонки v3:")
        for i, col in enumerate(v3_df.columns, 1):
            print(f"  {i:2d}. {col}")
        
        print(f"\nКолонки v4:")
        for i, col in enumerate(v4_df.columns, 1):
            print(f"  {i:2d}. {col}")
        
        # Сравнение колонок
        v3_cols = set(v3_df.columns)
        v4_cols = set(v4_df.columns)
        
        missing_in_v4 = v3_cols - v4_cols
        extra_in_v4 = v4_cols - v3_cols
        
        if missing_in_v4:
            print(f"\n❌ ОТСУТСТВУЮТ В V4 ({len(missing_in_v4)} колонок):")
            for col in sorted(missing_in_v4):
                print(f"  - {col}")
        
        if extra_in_v4:
            print(f"\n⚠️ ЛИШНИЕ В V4 ({len(extra_in_v4)} колонок):")
            for col in sorted(extra_in_v4):
                print(f"  - {col}")
        
        # Проверка порядка колонок
        if list(v3_df.columns) != list(v4_df.columns):
            print(f"\n⚠️ ПОРЯДОК КОЛОНОК РАЗЛИЧАЕТСЯ")
            print("\nРазличия в порядке:")
            for i, (v3_col, v4_col) in enumerate(zip(v3_df.columns, v4_df.columns), 1):
                if v3_col != v4_col:
                    print(f"  Позиция {i}: v3='{v3_col}' vs v4='{v4_col}'")
        else:
            print(f"\n✅ ПОРЯДОК КОЛОНОК СОВПАДАЕТ")
        
        # Проверка первых строк данных
        if not v3_df.empty and not v4_df.empty:
            print(f"\nПервая строка v3:")
            for col in v3_df.columns[:5]:  # Первые 5 колонок
                val = v3_df.iloc[0][col]
                print(f"  {col}: {val}")
            
            print(f"\nПервая строка v4:")
            for col in v4_df.columns[:5]:  # Первые 5 колонок
                val = v4_df.iloc[0][col]
                print(f"  {col}: {val}")
    
    print(f"\n{'='*80}")
    print("ИТОГО:")
    print('='*80)
    print("Проверьте расхождения выше и исправьте структуру v4.")

if __name__ == '__main__':
    compare_sheets()
