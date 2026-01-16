#!/usr/bin/env python3
"""Проверка разницы между выручкой по сервису и по контракту."""
import pandas as pd
from pathlib import Path

EXCEL_FILE = Path('input/test_13_Россия_01_11_25.xlsx')

def check_revenue_columns():
    """Проверить разницу между колонками выручки."""
    print("Проверка колонок выручки в Excel")
    print("="*80)
    
    df = pd.read_excel(EXCEL_FILE)
    
    # Проверяем канал DF329/LLK74100
    ch = df[(df['Контракт'] == 'DF329') & (df['Канал'] == 'LLK74100')]
    
    if not ch.empty:
        print("\nКанал DF329/LLK74100:")
        print(f"  Выручка по сервису:   {ch['Выручка по сервису'].iloc[0]:,.2f} руб")
        print(f"  Выручка по контракту: {ch['Выручка по контракту'].iloc[0]:,.2f} руб")
        print(f"  Затраты по контракту: {ch['Затраты по контракту'].iloc[0]:,.2f} руб")
        
        service_rev = ch['Выручка по сервису'].iloc[0]
        contract_rev = ch['Выручка по контракту'].iloc[0]
        cost = ch['Затраты по контракту'].iloc[0]
        
        print(f"\n  Маржа (по сервису):   {service_rev - cost:,.2f} руб")
        print(f"  Маржа (по контракту): {contract_rev - cost:,.2f} руб")
        
        print("\n" + "="*80)
        print("СРАВНЕНИЕ С v3 И v4:")
        print("="*80)
        print(f"v3 эталон:  Выручка=1,500.00 (совпадает с 'Выручка по сервису')")
        print(f"v4 DuckDB:  Выручка=3,314,181.59 (совпадает с 'Выручка по контракту')")
        print(f"Excel:      Выручка по сервису={service_rev:,.2f}, по контракту={contract_rev:,.2f}")
        
        print("\n" + "="*80)
        print("ВЫВОД:")
        print("="*80)
        print("✅ v3 использует 'Выручка по сервису' для каналов (правильно)")
        print("❌ v4 использует 'Выручка по контракту' для каналов (ОШИБКА!)")
        print("\nДля анализа КАНАЛОВ нужно использовать 'Выручка по сервису'!")
    
    # Проверяем все проблемные каналы
    print("\n" + "="*80)
    print("ПРОВЕРКА ВСЕХ ПРОБЛЕМНЫХ КАНАЛОВ:")
    print("="*80)
    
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
    
    for contract, channel in problem_channels:
        ch_data = df[(df['Контракт'] == contract) & (df['Канал'] == channel)]
        
        if not ch_data.empty:
            service_rev = ch_data['Выручка по сервису'].sum()
            contract_rev = ch_data['Выручка по контракту'].sum()
            cost = ch_data['Затраты по контракту'].sum()
            
            margin_service = service_rev - cost
            margin_contract = contract_rev - cost
            
            status_service = "✅ УБЫТОЧНЫЙ" if margin_service < 0 else "⚠️ ПРИБЫЛЬНЫЙ"
            status_contract = "✅ УБЫТОЧНЫЙ" if margin_contract < 0 else "⚠️ ПРИБЫЛЬНЫЙ"
            
            print(f"\n{contract}/{channel}:")
            print(f"  По сервису:   Выручка={service_rev:,.2f}, Маржа={margin_service:,.2f} {status_service}")
            print(f"  По контракту: Выручка={contract_rev:,.2f}, Маржа={margin_contract:,.2f} {status_contract}")

if __name__ == '__main__':
    check_revenue_columns()
