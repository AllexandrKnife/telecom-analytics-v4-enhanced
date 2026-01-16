#!/usr/bin/env python3
"""Сравнение визуального форматирования v3 и v4."""
import openpyxl
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')
V4_REPORT = Path('output/v2/telecom_analysis_20260116_204217.xlsx')

def compare_formatting():
    """Сравнить форматирование v3 и v4."""
    print("Сравнение визуального форматирования v3 и v4")
    print("="*80)
    
    wb_v3 = openpyxl.load_workbook(V3_REPORT)
    wb_v4 = openpyxl.load_workbook(V4_REPORT)
    
    sheets_to_check = [
        '01_Аномальные_контракты',
        '02_Аномальные_каналы',
        '03_Фантомные_каналы',
        '04_Межрег_убыт_контракты',
        '05_Межрег_убыт_каналы',
    ]
    
    for sheet_name in sheets_to_check:
        if sheet_name not in wb_v3.sheetnames or sheet_name not in wb_v4.sheetnames:
            continue
            
        print(f"\n{'='*80}")
        print(f"Лист: {sheet_name}")
        print('='*80)
        
        ws_v3 = wb_v3[sheet_name]
        ws_v4 = wb_v4[sheet_name]
        
        # Сравниваем заголовок
        header_v3 = ws_v3[1][0]
        header_v4 = ws_v4[1][0]
        
        print(f"\nЦвет фона заголовка:")
        bg_v3 = header_v3.fill.start_color.rgb if header_v3.fill else None
        bg_v4 = header_v4.fill.start_color.rgb if header_v4.fill else None
        print(f"  v3: {bg_v3}")
        print(f"  v4: {bg_v4}")
        if bg_v3 == bg_v4:
            print("  ✅ СОВПАДАЕТ")
        else:
            print("  ❌ РАЗЛИЧАЕТСЯ")
        
        print(f"\nШрифт заголовка:")
        print(f"  v3: {header_v3.font.name}, размер {header_v3.font.size}, жирный: {header_v3.font.bold}")
        print(f"  v4: {header_v4.font.name}, размер {header_v4.font.size}, жирный: {header_v4.font.bold}")
        if (header_v3.font.name == header_v4.font.name and 
            header_v3.font.size == header_v4.font.size and 
            header_v3.font.bold == header_v4.font.bold):
            print("  ✅ СОВПАДАЕТ")
        else:
            print("  ❌ РАЗЛИЧАЕТСЯ")
        
        print(f"\nЗакрепление областей:")
        print(f"  v3: {ws_v3.freeze_panes}")
        print(f"  v4: {ws_v4.freeze_panes}")
        if ws_v3.freeze_panes == ws_v4.freeze_panes:
            print("  ✅ СОВПАДАЕТ")
        else:
            print("  ❌ РАЗЛИЧАЕТСЯ")
        
        print(f"\nАвтофильтр:")
        af_v3 = ws_v3.auto_filter.ref if ws_v3.auto_filter else None
        af_v4 = ws_v4.auto_filter.ref if ws_v4.auto_filter else None
        print(f"  v3: {af_v3}")
        print(f"  v4: {af_v4}")
        if af_v3 and af_v4:
            print("  ✅ ОБА ВКЛЮЧЕНЫ")
        elif not af_v3 and not af_v4:
            print("  ✅ ОБА ВЫКЛЮЧЕНЫ")
        else:
            print("  ❌ РАЗЛИЧАЕТСЯ")
    
    wb_v3.close()
    wb_v4.close()
    
    print(f"\n{'='*80}")
    print("ИТОГО:")
    print('='*80)
    print("Проверьте визуальное соответствие отчётов в Excel.")

if __name__ == '__main__':
    compare_formatting()
