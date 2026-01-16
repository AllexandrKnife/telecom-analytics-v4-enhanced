"""Реальная проверка листа 01."""
import pandas as pd

file = r'C:\Users\dkolchin\Desktop\MyWork\PandasAI_Project_v4_SQL\output\v2\telecom_analysis_20260117_015659.xlsx'

df = pd.read_excel(file, '01_Аномальные_контракты')

print('=== ЛИСТ 01: РЕАЛЬНАЯ ПРОВЕРКА ===')
print()

# ML Score
print('ML Score контракта:')
zeros = (df['ML score контракта'] == 0).sum()
non_zeros = (df['ML score контракта'] != 0).sum()
print(f'  Нулей: {zeros}')
print(f'  Не-нулей: {non_zeros}')
print(f'  Мин: {df["ML score контракта"].min()}')
print(f'  Макс: {df["ML score контракта"].max()}')
print()

# Причина аномалии
print('Причина аномалии (первые 5):')
for i, r in enumerate(df['Причина аномалии'].head(5), 1):
    print(f'  {i}. {r[:120]}...')
print()

# Проверка эмодзи
has_red = df['Причина аномалии'].str.contains('🔴', na=False).any()
has_yellow = df['Причина аномалии'].str.contains('🟡', na=False).any()
has_info = df['Причина аномалии'].str.contains('ℹ️', na=False).any()
has_priority = df['Причина аномалии'].str.contains('ПРИОРИТЕТ', na=False).any()
has_recommend = df['Причина аномалии'].str.contains('Рекомендуется', na=False).any()

print('Эмодзи:')
print(f'  🔴 (красный): {has_red}')
print(f'  🟡 (желтый): {has_yellow}')
print(f'  ℹ️ (инфо): {has_info}')
print(f'  ПРИОРИТЕТ: {has_priority}')
print(f'  Рекомендуется: {has_recommend}')
