"""Проверка колонки Стратегический."""
import pandas as pd

# Проверяем исходный файл
print('=== ИСХОДНЫЙ ФАЙЛ ===')
df = pd.read_excel('input/13_Россия_01_11_25.xlsx')
print(f'Всего колонок: {len(df.columns)}')

# Ищем колонку со словом "стратег"
strategic_cols = [c for c in df.columns if 'страт' in c.lower()]
print(f'\nКолонки со словом "стратег": {strategic_cols}')

if strategic_cols:
    col = strategic_cols[0]
    print(f'\nКолонка: {col}')
    print(f'Тип: {df[col].dtype}')
    print(f'Уникальные значения: {df[col].unique()}')
    print(f'\nРаспределение:')
    print(df[col].value_counts())

# Проверяем v3
print('\n=== V3 ОТЧЁТ ===')
v3 = pd.read_excel('C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/analysis_report_20260116_051254.xlsx', 
                   '01_Аномальные_контракты')
print(f'Стратегический в v3:')
print(v3['Стратегический'].value_counts())

# Проверяем v4
print('\n=== V4 ОТЧЁТ ===')
v4 = pd.read_excel('C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_001916.xlsx',
                   '01_Аномальные_контракты')
print(f'Стратегический в v4:')
print(v4['Стратегический'].value_counts())

# Проверяем ML score
print('\n=== ML SCORE ===')
print(f'v3 ML score (мин/макс): {v3["ML score контракта"].min():.6f} / {v3["ML score контракта"].max():.6f}')
print(f'v4 ML score (мин/макс): {v4["ML score контракта"].min():.6f} / {v4["ML score контракта"].max():.6f}')
print(f'\nv4 ML score == 0: {(v4["ML score контракта"] == 0).sum()} из {len(v4)}')
