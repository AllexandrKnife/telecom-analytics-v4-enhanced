#!/usr/bin/env python3
"""Проверка убытков каналов в v3 эталоне."""
import pandas as pd
from pathlib import Path

V3_REPORT = Path(r'c:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v3\output\v2\analysis_report_20260115_234218.xlsx')

def check_v3_losses():
    """Проверить убытки каналов в v3."""
    print("Проверка убытков каналов в v3 эталоне")
    print("="*80)
    
    v3 = pd.read_excel(V3_REPORT, sheet_name='05_Межрег_убыт_каналы')
    
    print(f"\nВсего каналов в v3: {len(v3)}")
    
    print("\nТоп-5 каналов по убытку:")
    top5 = v3.nlargest(5, 'Убыток канала (руб)')
    print(top5[['Контракт', 'Канал', 'Убыток канала (руб)']].to_string(index=False))
    
    print(f"\nМаксимальный убыток: {v3['Убыток канала (руб)'].max():,.2f} руб")
    print(f"Минимальный убыток: {v3['Убыток канала (руб)'].min():,.2f} руб")
    print(f"Средний убыток: {v3['Убыток канала (руб)'].mean():,.2f} руб")
    
    # Проверяем, есть ли каналы с убытком > 40 млн
    high_loss = v3[v3['Убыток канала (руб)'] > 40_000_000]
    print(f"\nКаналов с убытком > 40 млн: {len(high_loss)}")
    
    if not high_loss.empty:
        print("\nКаналы с убытком > 40 млн:")
        print(high_loss[['Контракт', 'Канал', 'Убыток канала (руб)']].to_string(index=False))
    
    print("\n" + "="*80)
    print("ВЫВОД:")
    print("="*80)
    print("Канал SRV23102/LCL6752 имеет убыток 49.4 млн руб.")
    print("Если в v3 нет каналов с таким большим убытком,")
    print("значит v3 применяет какой-то порог или фильтр.")

if __name__ == '__main__':
    check_v3_losses()
