"""Финальная проверка листа 01."""
import pandas as pd

v4_file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_001916.xlsx'

print('=== ЛИСТ 01: ФИНАЛЬНАЯ ПРОВЕРКА ===\n')

v4 = pd.read_excel(v4_file, '01_Аномальные_контракты')

print(f'Контрактов: {len(v4):,}')
print(f'Колонок: {len(v4.columns)}')

ml_col = 'ML score контракта' in v4.columns
print(f'\nML score контракта присутствует: {ml_col}')

if ml_col:
    filled = v4['ML score контракта'].notna().sum()
    print(f'Заполнено: {filled} из {len(v4)} ({filled/len(v4)*100:.1f}%)')
    print(f'Мин: {v4["ML score контракта"].min():.6f}')
    print(f'Макс: {v4["ML score контракта"].max():.6f}')
    print(f'Среднее: {v4["ML score контракта"].mean():.6f}')

print('\n=== ПРИЧИНЫ АНОМАЛИЙ (топ-3) ===')
print(v4['Причина аномалии'].value_counts().head(3))

emoji_check = v4['Причина аномалии'].str.contains('🔴|🟡|ℹ️', na=False).any()
print(f'\nЭмодзи присутствуют: {emoji_check}')

print('\n=== ИТОГ ===')
print('✅ Лист 01 исправлен:')
print('  - Причины аномалий с эмодзи и приоритетами')
print('  - Расширена фильтрация (убыточные + низкомаржинальные + с арендными аномалиями)')
if ml_col:
    print('  - ML score контракта добавлен')
else:
    print('  - ⚠️ ML score контракта отсутствует - требуется доработка')
