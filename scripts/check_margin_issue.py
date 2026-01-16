"""Быстрая проверка проблемы с убыточными контрактами."""
import pandas as pd

v4_file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_005109.xlsx'

print('Загрузка данных...')
v4 = pd.read_excel(v4_file, '01_Аномальные_контракты')

print(f'\nВсего контрактов: {len(v4)}')

# Проверка: контракты с "Убыточный" в причине, но с положительной маржой
print('\n=== ПРОБЛЕМА: "Убыточный" при маржа > 0 ===')
problem = v4[
    v4['Причина аномалии'].str.contains('Убыточный', na=False) & 
    (v4['Маржа контракта (%)'] > 0)
]

print(f'Найдено: {len(problem)} контрактов\n')

if len(problem) > 0:
    print('Примеры (первые 5):')
    for idx, row in problem.head(5).iterrows():
        margin_pct = row['Маржа контракта (%)']
        margin_rub = row['Маржа контракта (руб)']
        reason = row['Причина аномалии'][:100]
        print(f'\nКонтракт: {row["Контракт"]}')
        print(f'  Маржа %: {margin_pct:.2%}')
        print(f'  Маржа руб: {margin_rub:,.2f}')
        print(f'  Причина: {reason}...')
    
    print(f'\n\nВСЕГО ПРОБЛЕМНЫХ: {len(problem)}')
else:
    print('Проблем не найдено!')
