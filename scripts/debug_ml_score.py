"""Отладка проблемы с ML Score на листе 02."""
import pandas as pd

file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_010113.xlsx'

print('=== ОТЛАДКА ML SCORE НА ЛИСТЕ 02 ===\n')

df = pd.read_excel(file, '02_Аномальные_каналы')

print(f'Всего каналов: {len(df)}')
print(f'\nКолонки с ML:')
ml_cols = [c for c in df.columns if 'ML' in c or 'ml' in c.lower() or 'score' in c.lower()]
for col in ml_cols:
    print(f'  - {col}')

if 'ML score' in df.columns:
    print(f'\nML score:')
    print(f'  Тип: {df["ML score"].dtype}')
    print(f'  Нулей: {(df["ML score"] == 0).sum()}')
    print(f'  Не-нулей: {(df["ML score"] != 0).sum()}')
    print(f'  NaN: {df["ML score"].isna().sum()}')
    print(f'  Мин: {df["ML score"].min()}')
    print(f'  Макс: {df["ML score"].max()}')
    print(f'\nПример значений (первые 10):')
    print(df[['Контракт', 'Канал', 'ML score']].head(10))

# Проверяем другие колонки с флагами
print(f'\n=== ФЛАГИ АНОМАЛИЙ ===')
flag_cols = [c for c in df.columns if 'Флаг' in c]
for col in flag_cols:
    unique_vals = df[col].unique()
    print(f'{col}: {unique_vals}')
