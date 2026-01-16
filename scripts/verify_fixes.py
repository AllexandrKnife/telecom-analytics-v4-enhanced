"""Проверка исправлений: ML score и Стратегический."""
import pandas as pd

v3_file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/analysis_report_20260116_051254.xlsx'
v4_file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_003427.xlsx'

print('=== ПРОВЕРКА ИСПРАВЛЕНИЙ ЛИСТА 01 ===\n')

v3 = pd.read_excel(v3_file, '01_Аномальные_контракты')
v4 = pd.read_excel(v4_file, '01_Аномальные_контракты')

print(f'Контрактов: v3={len(v3)}, v4={len(v4)}')

# 1. ML Score
print('\n--- ML SCORE ---')
print(f'v3: мин={v3["ML score контракта"].min():.6f}, макс={v3["ML score контракта"].max():.6f}')
print(f'v4: мин={v4["ML score контракта"].min():.6f}, макс={v4["ML score контракта"].max():.6f}')
v4_zeros = (v4["ML score контракта"] == 0).sum()
print(f'v4 нулей: {v4_zeros} из {len(v4)} ({v4_zeros/len(v4)*100:.1f}%)')

if v4_zeros == len(v4):
    print('❌ ПРОБЛЕМА: Все ML scores = 0!')
else:
    print('✅ ML scores заполнены корректно')

# 2. Стратегический
print('\n--- СТРАТЕГИЧЕСКИЙ ---')
print('v3:')
print(v3['Стратегический'].value_counts().sort_index())
print('\nv4:')
print(v4['Стратегический'].value_counts().sort_index())

print('\nТип данных:')
print(f'v3: {v3["Стратегический"].dtype}')
print(f'v4: {v4["Стратегический"].dtype}')

# Проверяем соответствие сегментам
print('\n--- ПРОВЕРКА ЛОГИКИ СТРАТЕГИЧЕСКИЙ ---')
print('v3 стратегические (1) по сегментам:')
strategic_v3 = v3[v3['Стратегический'] == 1]
print(strategic_v3['Сегмент'].value_counts())

print('\nv4 стратегические (1) по сегментам:')
strategic_v4 = v4[v4['Стратегический'] == 1]
print(strategic_v4['Сегмент'].value_counts())

# Проверяем что все G* и KEY помечены как стратегические
all_segments_v4 = [str(s) for s in v4['Сегмент'].unique() if pd.notna(s)]
g_segments = [s for s in all_segments_v4 if s.startswith('G')]
print(f'\nСегменты с G (глобальные): {", ".join(sorted(g_segments))}')

# Проверяем правильность маркировки
errors = []
for idx, row in v4.iterrows():
    seg = row['Сегмент']
    is_strat = row['Стратегический']
    expected = 1 if (seg == 'KEY' or (seg and str(seg).startswith('G'))) else 0
    if is_strat != expected:
        errors.append(f"Контракт {row['Контракт']}: сегмент={seg}, is_strategic={is_strat}, ожидалось={expected}")

if errors:
    print(f'\n❌ Найдено {len(errors)} ошибок в маркировке:')
    for e in errors[:5]:
        print(f'  {e}')
else:
    print('\n✅ Все контракты правильно помечены как стратегические/не стратегические')

print('\n=== ИТОГ ===')
ml_ok = v4_zeros < len(v4)
strategic_ok = len(errors) == 0 and v4['Стратегический'].dtype in ['int64', 'int32']

if ml_ok and strategic_ok:
    print('✅ ВСЕ ИСПРАВЛЕНИЯ ПРИМЕНЕНЫ КОРРЕКТНО')
else:
    if not ml_ok:
        print('❌ ML Score требует доработки')
    if not strategic_ok:
        print('❌ Стратегический требует доработки')
