#!/usr/bin/env python3
"""Сравнение колонок листов v3 и v4."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
V4_REPORT = Path('output/v2/telecom_analysis_20260116_195427.xlsx')

def compare_columns():
    """Сравнить колонки всех листов."""
    print("Сравнение структуры листов v3 и v4")
    print("="*80)
    
    sheets = [
        '00_Качество_данных',
        '01_Аномальные_контракты',
        '02_Аномальные_каналы',
        '03_Фантомные_каналы',
        '04_Межрег_убыт_контракты',
        '05_Межрег_убыт_каналы',
    ]
    
    for sheet in sheets:
        print(f"\n{'='*80}")
        print(f"Лист: {sheet}")
        print('='*80)
        
        try:
            v3 = pd.read_excel(V3_REPORT, sheet_name=sheet, nrows=0)
            v4 = pd.read_excel(V4_REPORT, sheet_name=sheet, nrows=0)
            
            v3_cols = set(v3.columns)
            v4_cols = set(v4.columns)
            
            missing_in_v4 = v3_cols - v4_cols
            extra_in_v4 = v4_cols - v3_cols
            
            print(f"v3: {len(v3_cols)} колонок")
            print(f"v4: {len(v4_cols)} колонок")
            print(f"Разница: {len(v4_cols) - len(v3_cols):+d}")
            
            if missing_in_v4:
                print(f"\n❌ Отсутствуют в v4 ({len(missing_in_v4)} колонок):")
                for col in sorted(missing_in_v4):
                    print(f"  - {col}")
            
            if extra_in_v4:
                print(f"\n⚠️ Лишние в v4 ({len(extra_in_v4)} колонок):")
                for col in sorted(extra_in_v4):
                    print(f"  - {col}")
            
            if not missing_in_v4 and not extra_in_v4:
                print("\n✅ Колонки полностью совпадают!")
            
            # Показываем порядок колонок
            if missing_in_v4 or extra_in_v4:
                print(f"\nПорядок колонок v3:")
                for i, col in enumerate(v3.columns, 1):
                    marker = "❌" if col in missing_in_v4 else "✅"
                    print(f"  {i:2d}. {marker} {col}")
                
        except Exception as e:
            print(f"❌ Ошибка: {e}")

if __name__ == '__main__':
    compare_columns()
