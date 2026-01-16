"""Проверка всех проблем."""
import pandas as pd

file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_011249.xlsx'

print('=' * 70)
print('ПРОВЕРКА ВСЕХ ПРОБЛЕМ')
print('=' * 70)

# 1. Лист 01: ML Score
print('\n1. ЛИСТ 01: ML Score контракта')
df1 = pd.read_excel(file, '01_Аномальные_контракты')
zeros = (df1['ML score контракта'] == 0).sum()
non_zeros = (df1['ML score контракта'] != 0).sum()
print(f'   Нулей: {zeros}, Не-нулей: {non_zeros}')
if zeros == len(df1):
    print('   ПРОБЛЕМА: ВСЕ ЗНАЧЕНИЯ = 0!')
else:
    print(f'   OK: Диапазон [{df1["ML score контракта"].min():.6f}, {df1["ML score контракта"].max():.6f}]')

# 2. Лист 01: Эмодзи
print('\n2. ЛИСТ 01: Эмодзи в Причина аномалии')
has_red = df1['Причина аномалии'].str.contains('ПРИОРИТЕТ', na=False).any()
has_yellow = df1['Причина аномалии'].str.contains('Рекомендуется', na=False).any()
has_info = df1['Причина аномалии'].str.contains('Для справки', na=False).any()
print(f'   ПРИОРИТЕТ (красный): {has_red}')
print(f'   Рекомендуется (желтый): {has_yellow}')
print(f'   Для справки (инфо): {has_info}')
print('   Примеры:')
for i, reason in enumerate(df1['Причина аномалии'].head(3), 1):
    print(f'   {i}. {reason[:70]}...')

# 3. Лист 03: Стратегический
print('\n3. ЛИСТ 03: Стратегический канал')
df3 = pd.read_excel(file, '03_Фантомные_каналы')
dtype = df3['Стратегический канал'].dtype
unique = df3['Стратегический канал'].unique()
print(f'   Тип: {dtype}')
print(f'   Уникальные: {unique}')
has_bool_text = any(str(v) in ['True', 'False'] for v in unique if pd.notna(v))
if has_bool_text:
    print('   ПРОБЛЕМА: Содержит True/False!')
else:
    print('   OK: Числовые значения')

# 4. Лист 04: Убыточный
print('\n4. ЛИСТ 04: Текст "Убыточный"')
df4 = pd.read_excel(file, '04_Межрег_убыт_контракты')
print(f'   Всего строк: {len(df4)}')
problem_cols = []
for col in df4.columns:
    if df4[col].dtype == 'object':
        if df4[col].astype(str).str.contains('Убыточный', na=False).any():
            count = df4[col].astype(str).str.contains('Убыточный', na=False).sum()
            problem_cols.append((col, count))

if problem_cols:
    print('   ПРОБЛЕМА: Найден текст "Убыточный":')
    for col, count in problem_cols:
        print(f'     - {col}: {count} строк')
else:
    print('   OK: Текст не найден')

print('\n' + '=' * 70)
