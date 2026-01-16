#!/usr/bin/env python3
"""Проверка колонки Стратегический канал в v3."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')

def check_strategic():
    """Проверить колонку Стратегический."""
    print("Проверка колонки Стратегический в v3 эталоне")
    print("="*80)
    
    sheets = {
        '01_Аномальные_контракты': 'Стратегический',
        '02_Аномальные_каналы': 'Стратегический канал',
        '03_Фантомные_каналы': 'Стратегический канал',
        '04_Межрег_убыт_контракты': 'Стратегический',
    }
    
    for sheet_name, col_name in sheets.items():
        print(f"\n{'='*80}")
        print(f"Лист: {sheet_name}")
        print('='*80)
        
        try:
            df = pd.read_excel(V3_REPORT, sheet_name=sheet_name)
            
            if col_name in df.columns:
                unique_vals = df[col_name].unique()
                filled = df[col_name].notna().sum()
                
                print(f"Колонка '{col_name}' присутствует")
                print(f"Заполненных значений: {filled} из {len(df)}")
                print(f"Уникальные значения: {unique_vals}")
                
                if filled > 0:
                    print("\nПримеры заполненных значений:")
                    filled_rows = df[df[col_name].notna()].head(3)
                    print(filled_rows[['Контракт', col_name]].to_string(index=False))
            else:
                print(f"Колонка '{col_name}' ОТСУТСТВУЕТ")
                
        except Exception as e:
            print(f"Ошибка: {e}")
    
    print(f"\n{'='*80}")
    print("ВЫВОД:")
    print('='*80)
    print("Если колонка пустая или отсутствует, можно добавить её как пустую в v4.")

if __name__ == '__main__':
    check_strategic()
