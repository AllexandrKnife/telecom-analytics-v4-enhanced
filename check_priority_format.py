import pandas as pd

# Читаем лист 01
df = pd.read_excel('output/v2/telecom_analysis_20260118_223209.xlsx', 
                   sheet_name='01_Аномальные_контракты', header=0)

print("Проверка первых 5 контрактов:")
print(df[['Контракт', 'Приоритет']].head())

print("\nТочное значение в колонке Приоритет для SRV22000:")
srv22000_row = df[df['Контракт'] == 'SRV22000']
if not srv22000_row.empty:
    srv22000 = srv22000_row['Приоритет'].iloc[0]
    print(f'  "{srv22000}"')
    print(f'Длина: {len(srv22000)}')
    print(f'Содержит "■ Критический": {"■ Критический" in srv22000}')
    print(f'Содержит "Критический": {"Критический" in srv22000}')
    print(f'Начинается с "■": {srv22000.startswith("■")}')
    print(f'repr: {repr(srv22000)}')

print("\nТочное значение в колонке Приоритет для SRV22300:")
srv22300_row = df[df['Контракт'] == 'SRV22300']
if not srv22300_row.empty:
    srv22300 = srv22300_row['Приоритет'].iloc[0]
    print(f'  "{srv22300}"')
    print(f'Длина: {len(srv22300)}')
    print(f'Содержит "■ Критический": {"■ Критический" in srv22300}')
    print(f'Содержит "Критический": {"Критический" in srv22300}')
    print(f'Начинается с "■": {srv22300.startswith("■")}')
    print(f'repr: {repr(srv22300)}')

print("\nВсе уникальные значения в колонке Приоритет:")
unique_priorities = df['Приоритет'].unique()
for i, val in enumerate(unique_priorities):
    print(f'{i+1}. {repr(val)}')