#!/usr/bin/env python3
"""Анализ визуального форматирования в v3 эталоне."""
import openpyxl
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')

def analyze_formatting():
    """Анализировать форматирование v3 эталона."""
    print("Анализ визуального форматирования v3 эталона")
    print("="*80)
    
    wb = openpyxl.load_workbook(V3_REPORT)
    
    sheets_to_check = [
        '01_Аномальные_контракты',
        '02_Аномальные_каналы',
        '03_Фантомные_каналы',
        '04_Межрег_убыт_контракты',
        '05_Межрег_убыт_каналы',
    ]
    
    for sheet_name in sheets_to_check:
        if sheet_name not in wb.sheetnames:
            continue
            
        print(f"\n{'='*80}")
        print(f"Лист: {sheet_name}")
        print('='*80)
        
        ws = wb[sheet_name]
        
        # Проверяем заголовок
        header_row = ws[1]
        first_cell = header_row[0]
        
        print(f"\nФорматирование заголовка:")
        if first_cell.fill and first_cell.fill.start_color:
            print(f"  Цвет фона: {first_cell.fill.start_color.rgb}")
        if first_cell.font:
            print(f"  Шрифт: {first_cell.font.name}, размер: {first_cell.font.size}")
            print(f"  Жирный: {first_cell.font.bold}")
            if first_cell.font.color:
                print(f"  Цвет текста: {first_cell.font.color.rgb}")
        
        # Проверяем ширину колонок
        print(f"\nШирина колонок (первые 5):")
        for i, col in enumerate(ws.iter_cols(min_row=1, max_row=1, max_col=5), 1):
            cell = col[0]
            col_letter = openpyxl.utils.get_column_letter(i)
            width = ws.column_dimensions[col_letter].width
            print(f"  {i}. {cell.value}: {width}")
        
        # Проверяем условное форматирование
        if ws.conditional_formatting:
            print(f"\nУсловное форматирование:")
            for cf_range, cf_rules in ws.conditional_formatting._cf_rules.items():
                print(f"  Диапазон: {cf_range}")
                for rule in cf_rules:
                    print(f"    Тип: {rule.type}")
                    if hasattr(rule, 'formula') and rule.formula:
                        print(f"    Формула: {rule.formula}")
                    if hasattr(rule, 'dxf') and rule.dxf:
                        if rule.dxf.fill:
                            print(f"    Цвет фона: {rule.dxf.fill.bgColor}")
        else:
            print(f"\nУсловное форматирование: НЕТ")
        
        # Проверяем freeze panes
        if ws.freeze_panes:
            print(f"\nЗакрепление областей: {ws.freeze_panes}")
        
        # Проверяем autofilter
        if ws.auto_filter:
            print(f"Автофильтр: {ws.auto_filter.ref}")
    
    wb.close()
    
    print(f"\n{'='*80}")
    print("ИТОГО:")
    print('='*80)
    print("Нужно синхронизировать:")
    print("1. Цвет фона заголовков")
    print("2. Шрифт заголовков (жирный, размер, цвет)")
    print("3. Ширину колонок")
    print("4. Условное форматирование (если есть)")
    print("5. Закрепление областей (freeze panes)")
    print("6. Автофильтр")

if __name__ == '__main__':
    analyze_formatting()
