"""Детальная проверка листа 02."""
import pandas as pd

v3_file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/analysis_report_20260116_051254.xlsx'
v4_file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_001916.xlsx'

print('=== ЛИСТ 02: ДЕТАЛЬНЫЙ АНАЛИЗ ===\n')

v3 = pd.read_excel(v3_file, '02_Аномальные_каналы')
v4 = pd.read_excel(v4_file, '02_Аномальные_каналы')

print(f'v3: {len(v3):,} каналов')
print(f'v4: {len(v4):,} каналов')
print(f'Разница: {len(v4) - len(v3):+,} ({(len(v4) - len(v3)) / len(v3) * 100:+.1f}%)')

# Проверяем причины аномалий
print('\n=== ПРИЧИНЫ АНОМАЛИЙ ===')
if 'Причина аномалии' in v3.columns:
    print('\nv3 (топ-5):')
    print(v3['Причина аномалии'].value_counts().head())
    
if 'Причина аномалии' in v4.columns:
    print('\nv4 (топ-5):')
    print(v4['Причина аномалии'].value_counts().head())

# Проверяем флаги аномалий
print('\n=== ФЛАГИ АНОМАЛИЙ В v4 ===')
if 'rent_anomaly_flag' in v4.columns:
    rent_count = (v4['rent_anomaly_flag'] == 1).sum()
    print(f'Арендные аномалии: {rent_count}')
    
if 'is_negative_margin' in v4.columns:
    margin_count = (v4['is_negative_margin'] == 1).sum()
    print(f'Отрицательная маржа: {margin_count}')
    
if 'is_phantom' in v4.columns:
    phantom_count = (v4['is_phantom'] == 1).sum()
    print(f'Фантомные: {phantom_count}')

# Проверяем маржу
print('\n=== МАРЖА ===')
if 'Маржа канала (%)' in v3.columns:
    low_margin_v3 = (v3['Маржа канала (%)'] < 5).sum()
    print(f'v3 с маржой < 5%: {low_margin_v3}')
    
if 'Маржа канала (%)' in v4.columns:
    low_margin_v4 = (v4['Маржа канала (%)'] < 5).sum()
    print(f'v4 с маржой < 5%: {low_margin_v4}')

match_pct = min(len(v3), len(v4)) / max(len(v3), len(v4)) * 100
status = '✅' if match_pct >= 95 else '⚠️' if match_pct >= 85 else '❌'
print(f'\n{status} Совпадение: {match_pct:.1f}%')
