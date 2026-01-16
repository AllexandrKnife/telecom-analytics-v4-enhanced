#!/usr/bin/env python3
"""Проверка исходного Excel файла для понимания расхождений."""
import pandas as pd
from pathlib import Path

EXCEL_FILE = Path('input/test_13_Россия_01_11_25.xlsx')

def check_excel_source():
    """Проверить исходный Excel файл."""
    print("Проверка исходного Excel файла")
    print("="*80)
    
    df = pd.read_excel(EXCEL_FILE)
    
    print(f"\nВсего строк в Excel: {len(df)}")
    
    # Проверяем канал DF329/LLK74100
    channel_data = df[(df['Контракт'] == 'DF329') & (df['Канал'] == 'LLK74100')]
    
    print(f"\nКанал DF329/LLK74100 в исходном Excel ({len(channel_data)} строк):")
    
    if not channel_data.empty:
        # Показываем ключевые колонки
        cols_to_show = ['Контракт', 'Канал', 'date_calendar', 'Выручка по сервису', 'Маржинальность по ресурсу руб']
        print(channel_data[cols_to_show].to_string(index=False))
        
        revenue_sum = channel_data['Выручка по сервису'].sum()
        # Вычисляем затраты через маржу: Cost = Revenue - Margin
        margin_sum_raw = channel_data['Маржинальность по ресурсу руб'].sum()
        cost_sum = revenue_sum - margin_sum_raw
        margin_sum = revenue_sum - cost_sum
        
        print("\n" + "="*80)
        print("СУММЫ из исходного Excel:")
        print("="*80)
        print(f"Выручка: {revenue_sum:,.2f} руб")
        print(f"Затраты: {cost_sum:,.2f} руб")
        print(f"Маржа: {margin_sum:,.2f} руб")
        
        print("\n" + "="*80)
        print("СРАВНЕНИЕ:")
        print("="*80)
        print(f"Excel (исходник): Выручка={revenue_sum:,.2f}, Затраты={cost_sum:,.2f}, Маржа={margin_sum:,.2f}")
        print(f"v4 (DuckDB):      Выручка=3,314,181.59, Затраты=2,359,352.61, Маржа=954,828.98")
        print(f"v3 (эталон):      Выручка=1,500.00, Затраты=2,359,353.00, Маржа=-2,357,853.00")
        
        if abs(revenue_sum - 3314181.59) < 1:
            print("\n✅ v4 ПРАВИЛЬНО читает данные из Excel!")
            print("⚠️ v3 использует ДРУГИЕ данные — возможно, устаревший кэш или другую версию файла")
        else:
            print(f"\n❌ Расхождение между Excel и v4: {abs(revenue_sum - 3314181.59):.2f} руб")
    else:
        print("❌ Канал DF329/LLK74100 НЕ НАЙДЕН в исходном Excel!")
    
    # Проверяем все проблемные каналы
    print(f"\n{'='*80}")
    print("ПРОВЕРКА ВСЕХ ПРОБЛЕМНЫХ КАНАЛОВ:")
    print(f"{'='*80}")
    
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
            revenue = ch_data['Выручка по сервису'].sum()
            margin_raw = ch_data['Маржинальность по ресурсу руб'].sum()
            cost = revenue - margin_raw
            margin = revenue - cost
            
            status = "✅ УБЫТОЧНЫЙ" if margin < 0 else "⚠️ ПРИБЫЛЬНЫЙ"
            print(f"\n{status} {contract}/{channel}:")
            print(f"  Excel: Выручка={revenue:,.2f}, Затраты={cost:,.2f}, Маржа={margin:,.2f}")
        else:
            print(f"\n❌ {contract}/{channel}: НЕ НАЙДЕН в Excel")

if __name__ == '__main__':
    check_excel_source()
