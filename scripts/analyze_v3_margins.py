#!/usr/bin/env python3
"""Анализ маржи в эталонном отчёте v3."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')

def analyze_v3_margins():
    """Анализировать маржу в v3."""
    print("Анализ маржи в эталонном отчёте v3 (лист 05)")
    print("="*80)
    
    v3 = pd.read_excel(V3_REPORT, sheet_name='05_Межрег_убыт_каналы')
    
    print(f"\nВсего каналов в v3: {len(v3)}")
    print(f"\nКолонки v3:")
    for i, col in enumerate(v3.columns, 1):
        print(f"  {i}. {col}")
    
    # Ищем колонки с маржой
    margin_cols = [c for c in v3.columns if 'маржа' in c.lower() or 'убыток' in c.lower()]
    print(f"\nКолонки с маржой/убытком:")
    for col in margin_cols:
        print(f"  - {col}")
    
    # Проверяем проблемные каналы
    problem_channels = [
        ('DF329', 'LLK74100'),
        ('HB201', 'LCL322'),
        ('U13GE', 'LLK83743'),
        ('U13GE', 'LLK85202'),
        ('U50OD', 'LLK84425'),
        ('U50OD', 'LLK84426'),
        ('U66AR', 'LLK68815'),
        ('UD8R5', 'LLK83732')
    ]
    
    print(f"\n{'='*80}")
    print("ПРОБЛЕМНЫЕ КАНАЛЫ (прибыльные в v4, убыточные в v3):")
    print(f"{'='*80}")
    
    for contract, channel in problem_channels:
        row = v3[(v3['Контракт'] == contract) & (v3['Канал'] == channel)]
        
        if row.empty:
            print(f"\n❌ {contract}/{channel}: НЕ НАЙДЕН в v3!")
        else:
            print(f"\n✅ {contract}/{channel}:")
            
            # Выводим все колонки с маржой
            for col in margin_cols:
                if col in row.columns:
                    value = row[col].iloc[0]
                    print(f"  {col}: {value}")
            
            # Выводим также выручку и затраты если есть
            revenue_cols = [c for c in v3.columns if 'выручка' in c.lower()]
            cost_cols = [c for c in v3.columns if 'затрат' in c.lower()]
            
            for col in revenue_cols:
                if col in row.columns:
                    value = row[col].iloc[0]
                    print(f"  {col}: {value}")
            
            for col in cost_cols:
                if col in row.columns:
                    value = row[col].iloc[0]
                    print(f"  {col}: {value}")
    
    print(f"\n{'='*80}")
    print("СТАТИСТИКА:")
    print(f"{'='*80}")
    
    # Проверяем распределение маржи
    if margin_cols:
        main_margin_col = margin_cols[0]
        print(f"\nРаспределение по колонке '{main_margin_col}':")
        print(f"  Убыточных (< 0): {(v3[main_margin_col] < 0).sum()}")
        print(f"  Прибыльных (> 0): {(v3[main_margin_col] > 0).sum()}")
        print(f"  Нулевых (= 0): {(v3[main_margin_col] == 0).sum()}")

if __name__ == '__main__':
    analyze_v3_margins()
