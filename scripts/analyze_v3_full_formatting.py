#!/usr/bin/env python3
"""Детальный анализ всего форматирования v3 эталона."""
import openpyxl
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')

def analyze_full_formatting():
    """Детальный анализ форматирования."""
    print("ДЕТАЛЬНЫЙ АНАЛИЗ ФОРМАТИРОВАНИЯ V3")
    print("="*80)
    
    wb = openpyxl.load_workbook(V3_REPORT)
    
    # Особое внимание к листу 00
    sheet_name = '00_Качество_данных'
    
    if sheet_name in wb.sheetnames:
        print(f"\n{'='*80}")
        print(f"ЛИСТ 00: ДЕТАЛЬНЫЙ АНАЛИЗ")
        print('='*80)
        
        ws = wb[sheet_name]
        
        print(f"\nОбщая информация:")
        print(f"  Строк с данными: {ws.max_row}")
        print(f"  Колонок с данными: {ws.max_column}")
        
        print(f"\nПервые 10 строк:")
        for row_idx in range(1, min(11, ws.max_row + 1)):
            row_data = []
            for col_idx in range(1, ws.max_column + 1):
                cell = ws.cell(row_idx, col_idx)
                value = str(cell.value) if cell.value is not None else ""
                row_data.append(value[:30])  # Обрезаем длинные значения
            print(f"  Строка {row_idx}: {' | '.join(row_data)}")
        
        print(f"\nШирина всех колонок:")
        for col_idx in range(1, ws.max_column + 1):
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            width = ws.column_dimensions[col_letter].width
            cell = ws.cell(1, col_idx)
            header = str(cell.value) if cell.value else f"Col{col_idx}"
            print(f"  {col_letter} ({header[:20]}): {width}")
        
        print(f"\nВысота первых 10 строк:")
        for row_idx in range(1, min(11, ws.max_row + 1)):
            height = ws.row_dimensions[row_idx].height
            print(f"  Строка {row_idx}: {height}")
        
        print(f"\nФорматирование ячеек (первые 5 строк):")
        for row_idx in range(1, min(6, ws.max_row + 1)):
            for col_idx in range(1, min(4, ws.max_column + 1)):
                cell = ws.cell(row_idx, col_idx)
                print(f"\n  Ячейка {cell.coordinate}:")
                print(f"    Значение: {cell.value}")
                if cell.fill and cell.fill.start_color:
                    print(f"    Фон: {cell.fill.start_color.rgb}")
                if cell.font:
                    print(f"    Шрифт: {cell.font.name}, размер {cell.font.size}, жирный: {cell.font.bold}")
                if cell.border:
                    borders = []
                    if cell.border.left and cell.border.left.style:
                        borders.append(f"left: {cell.border.left.style}")
                    if cell.border.right and cell.border.right.style:
                        borders.append(f"right: {cell.border.right.style}")
                    if cell.border.top and cell.border.top.style:
                        borders.append(f"top: {cell.border.top.style}")
                    if cell.border.bottom and cell.border.bottom.style:
                        borders.append(f"bottom: {cell.border.bottom.style}")
                    if borders:
                        print(f"    Границы: {', '.join(borders)}")
                if cell.alignment:
                    print(f"    Выравнивание: horizontal={cell.alignment.horizontal}, vertical={cell.alignment.vertical}")
    
    # Анализ листов 01-05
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
        print(f"ЛИСТ: {sheet_name}")
        print('='*80)
        
        ws = wb[sheet_name]
        
        print(f"\nШирина первых 10 колонок:")
        for col_idx in range(1, min(11, ws.max_column + 1)):
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            width = ws.column_dimensions[col_letter].width
            cell = ws.cell(1, col_idx)
            header = str(cell.value) if cell.value else f"Col{col_idx}"
            print(f"  {col_letter}. {header[:30]}: {width}")
        
        print(f"\nВысота строки заголовка:")
        height = ws.row_dimensions[1].height
        print(f"  Строка 1: {height}")
        
        print(f"\nГраницы ячеек заголовка (первые 3 колонки):")
        for col_idx in range(1, min(4, ws.max_column + 1)):
            cell = ws.cell(1, col_idx)
            if cell.border:
                borders = []
                if cell.border.left and cell.border.left.style:
                    borders.append(f"left: {cell.border.left.style}")
                if cell.border.right and cell.border.right.style:
                    borders.append(f"right: {cell.border.right.style}")
                if cell.border.top and cell.border.top.style:
                    borders.append(f"top: {cell.border.top.style}")
                if cell.border.bottom and cell.border.bottom.style:
                    borders.append(f"bottom: {cell.border.bottom.style}")
                print(f"  {cell.coordinate}: {', '.join(borders) if borders else 'нет границ'}")
    
    wb.close()
    
    print(f"\n{'='*80}")
    print("ИТОГО - ЧТО НУЖНО СИНХРОНИЗИРОВАТЬ:")
    print('='*80)
    print("1. Ширину каждой колонки (точные значения из v3)")
    print("2. Высоту строк (особенно заголовков)")
    print("3. Границы ячеек (все стороны)")
    print("4. Лист 00: полностью переделать структуру и содержание")
    print("5. Выравнивание текста в ячейках")

if __name__ == '__main__':
    analyze_full_formatting()
