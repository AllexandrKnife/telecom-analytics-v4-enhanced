"""Детальная проверка всех листов."""
import pandas as pd

file = r'C:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v4_SQL\output\v2\telecom_analysis_20260117_014037.xlsx'

print('=' * 80)
print('ДЕТАЛЬНАЯ ПРОВЕРКА ВСЕХ ЛИСТОВ')
print('=' * 80)

# ЛИСТ 01
print('\n' + '=' * 80)
print('ЛИСТ 01: Аномальные контракты')
print('=' * 80)
df1 = pd.read_excel(file, '01_Аномальные_контракты')
print(f'Строк: {len(df1)}')
print(f'Колонок: {len(df1.columns)}')
print('\nВСЕ КОЛОНКИ:')
for i, col in enumerate(df1.columns, 1):
    print(f'  {i:2d}. {col}')

print('\nПРОВЕРКА ЗНАЧЕНИЙ:')
if 'ML score контракта' in df1.columns:
    zeros = (df1['ML score контракта'] == 0).sum()
    print(f'  ML score контракта: {zeros} нулей из {len(df1)}')
if 'Стратегический' in df1.columns:
    print(f'  Стратегический: {df1["Стратегический"].unique()}')
if 'Причина аномалии' in df1.columns:
    has_emoji = df1['Причина аномалии'].str.contains('ПРИОРИТЕТ|Рекомендуется|Для справки', na=False).any()
    print(f'  Причина аномалии: эмодзи={has_emoji}')
    print(f'  Пример: {df1["Причина аномалии"].iloc[0][:100]}...')

# ЛИСТ 02
print('\n' + '=' * 80)
print('ЛИСТ 02: Аномальные каналы')
print('=' * 80)
df2 = pd.read_excel(file, '02_Аномальные_каналы')
print(f'Строк: {len(df2)}')
print(f'Колонок: {len(df2.columns)}')
print('\nВСЕ КОЛОНКИ:')
for i, col in enumerate(df2.columns, 1):
    print(f'  {i:2d}. {col}')

has_reason = 'Причина аномалии канала' in df2.columns
print(f'\n❌ КРИТИЧНО: Колонка "Причина аномалии канала" {"ПРИСУТСТВУЕТ" if has_reason else "ОТСУТСТВУЕТ"}')

# ЛИСТ 03
print('\n' + '=' * 80)
print('ЛИСТ 03: Фантомные каналы')
print('=' * 80)
df3 = pd.read_excel(file, '03_Фантомные_каналы')
print(f'Строк: {len(df3)}')
print(f'Колонок: {len(df3.columns)}')
print('\nФЛАГИ И СТРАТЕГИЧЕСКИЙ:')
for col in df3.columns:
    if 'Флаг' in col or 'Стратегический' in col:
        unique = df3[col].unique()
        dtype = df3[col].dtype
        print(f'  {col}: тип={dtype}, значения={unique}')
        if dtype == 'object':
            print(f'    ❌ КРИТИЧНО: Тип object вместо числового!')

# ЛИСТ 04
print('\n' + '=' * 80)
print('ЛИСТ 04: Межрегиональные убыточные контракты')
print('=' * 80)
df4 = pd.read_excel(file, '04_Межрег_убыт_контракты')
print(f'Строк: {len(df4)}')
if 'Стратегический' in df4.columns:
    print(f'Стратегический: тип={df4["Стратегический"].dtype}, значения={df4["Стратегический"].unique()}')

# ЛИСТ 05
print('\n' + '=' * 80)
print('ЛИСТ 05: Межрегиональные убыточные каналы')
print('=' * 80)
df5 = pd.read_excel(file, '05_Межрег_убыт_каналы')
print(f'Строк: {len(df5)}')
print(f'Колонок: {len(df5.columns)}')
print('\nВСЕ КОЛОНКИ:')
for i, col in enumerate(df5.columns, 1):
    print(f'  {i:2d}. {col}')

has_strategic = 'Стратегический' in df5.columns or 'Стратегический канал' in df5.columns
print(f'\n❌ КРИТИЧНО: Колонка "Стратегический" {"ПРИСУТСТВУЕТ" if has_strategic else "ОТСУТСТВУЕТ"}')

print('\n' + '=' * 80)
print('КОНЕЦ ПРОВЕРКИ')
print('=' * 80)
