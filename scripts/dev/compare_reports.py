#!/usr/bin/env python3
"""Сравнение отчётов v3 и v4."""
import pandas as pd
from pathlib import Path

ref_file = Path(r'C:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
# Найти последний отчёт
import glob
reports = sorted(glob.glob('output/v2/telecom_analysis_*.xlsx'), reverse=True)
new_file = Path(reports[0]) if reports else Path('output/v2/telecom_analysis_20260116_043216.xlsx')

print('=' * 80)
print('СРАВНЕНИЕ ОТЧЁТОВ V3 VS V4')
print('=' * 80)
print(f'Эталон v3: {ref_file.name}')
print(f'Новый v4:  {new_file.name}')
print()

ref_sheets = pd.ExcelFile(ref_file).sheet_names
new_sheets = pd.ExcelFile(new_file).sheet_names

for sheet in ref_sheets:
    if sheet not in new_sheets:
        print(f'❌ {sheet}: ОТСУТСТВУЕТ В V4')
        continue
    
    ref_df = pd.read_excel(ref_file, sheet_name=sheet)
    new_df = pd.read_excel(new_file, sheet_name=sheet)
    
    match = '✅' if ref_df.shape == new_df.shape else '❌'
    print(f'{match} {sheet}:')
    print(f'   Эталон: {ref_df.shape[0]} строк × {ref_df.shape[1]} колонок')
    print(f'   Новый:  {new_df.shape[0]} строк × {new_df.shape[1]} колонок')
    
    if ref_df.shape != new_df.shape:
        print(f'   Δ строк: {new_df.shape[0] - ref_df.shape[0]:+d}')
        print(f'   Δ колонок: {new_df.shape[1] - ref_df.shape[1]:+d}')
    print()

print('=' * 80)
