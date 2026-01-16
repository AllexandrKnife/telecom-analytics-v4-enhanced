"""Проверка листа 01 после исправлений."""
import pandas as pd

v3_file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/analysis_report_20260116_051254.xlsx'
v4_file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_001916.xlsx'

print('=== ПРОВЕРКА ЛИСТА 01: АНОМАЛЬНЫЕ КОНТРАКТЫ ===\n')

v3 = pd.read_excel(v3_file, '01_Аномальные_контракты')
v4 = pd.read_excel(v4_file, '01_Аномальные_контракты')

print(f'v3: {len(v3):,} контрактов')
print(f'v4: {len(v4):,} контрактов')
print(f'Разница: {len(v4) - len(v3):+,} ({(len(v4) - len(v3)) / len(v3) * 100:+.1f}%)')

print('\n=== КОЛОНКИ ===')
print(f'v3: {len(v3.columns)} колонок')
print(f'v4: {len(v4.columns)} колонок')

ml_in_v3 = 'ML score контракта' in v3.columns
ml_in_v4 = 'ML score контракта' in v4.columns
print(f'\nML score в v3: {ml_in_v3}')
print(f'ML score в v4: {ml_in_v4}')

if ml_in_v4:
    filled = v4['ML score контракта'].notna().sum()
    print(f'ML score заполнен: {filled} из {len(v4)} ({filled/len(v4)*100:.1f}%)')

print('\n=== ПРИЧИНЫ АНОМАЛИЙ (топ-5) ===')
print('\nv3:')
print(v3['Причина аномалии'].value_counts().head())
print('\nv4:')
print(v4['Причина аномалии'].value_counts().head())

# Проверка эмодзи
v3_has_emoji = v3['Причина аномалии'].str.contains('🔴|🟡|ℹ️', na=False).any()
v4_has_emoji = v4['Причина аномалии'].str.contains('🔴|🟡|ℹ️', na=False).any()
print(f'\nЭмодзи в v3: {v3_has_emoji}')
print(f'Эмодзи в v4: {v4_has_emoji}')

match_pct = min(len(v3), len(v4)) / max(len(v3), len(v4)) * 100
status = '✅' if match_pct >= 95 else '⚠️' if match_pct >= 85 else '❌'
print(f'\n{status} Совпадение: {match_pct:.1f}%')
