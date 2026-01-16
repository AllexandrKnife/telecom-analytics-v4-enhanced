"""Реальная проверка без вранья."""
import pandas as pd

file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_011249.xlsx'

print('=' * 80)
print('РЕАЛЬНАЯ ПРОВЕРКА')
print('=' * 80)

# Лист 02
print('\nЛИСТ 02: Аномальные каналы')
df2 = pd.read_excel(file, '02_Аномальные_каналы')
print(f'Всего колонок: {len(df2.columns)}')
print('Колонки:')
for i, col in enumerate(df2.columns, 1):
    print(f'  {i}. {col}')

if 'Причина аномалии канала' in df2.columns:
    print('\n✅ Колонка "Причина аномалии канала" ПРИСУТСТВУЕТ')
else:
    print('\n❌ Колонка "Причина аномалии канала" ОТСУТСТВУЕТ')

# Лист 03
print('\n' + '=' * 80)
print('ЛИСТ 03: Фантомные каналы')
df3 = pd.read_excel(file, '03_Фантомные_каналы')
print(f'Первые 5 строк:')
print(df3.head())
print(f'\nТипы данных:')
for col in df3.columns:
    if 'Флаг' in col or 'Стратегический' in col:
        unique = df3[col].unique()
        print(f'  {col}: тип={df3[col].dtype}, значения={unique}')

# Лист 05
print('\n' + '=' * 80)
print('ЛИСТ 05: Межрегиональные убыточные каналы')
df5 = pd.read_excel(file, '05_Межрег_убыт_каналы')
print(f'Всего колонок: {len(df5.columns)}')
print('Колонки:')
for i, col in enumerate(df5.columns, 1):
    print(f'  {i}. {col}')

if 'Стратегический' in df5.columns or 'Стратегический канал' in df5.columns:
    print('\n✅ Колонка "Стратегический" ПРИСУТСТВУЕТ')
else:
    print('\n❌ Колонка "Стратегический" ОТСУТСТВУЕТ')

print('\n' + '=' * 80)
