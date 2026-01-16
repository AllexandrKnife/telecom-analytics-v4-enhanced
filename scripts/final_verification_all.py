"""Финальная проверка всех исправлений."""
import pandas as pd

file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_011249.xlsx'

print('=' * 80)
print('ФИНАЛЬНАЯ ПРОВЕРКА ВСЕХ ИСПРАВЛЕНИЙ')
print('=' * 80)

all_ok = True

# 1. Лист 01: ML Score контракта
print('\n1. ЛИСТ 01: ML Score контракта')
df1 = pd.read_excel(file, '01_Аномальные_контракты')
zeros = (df1['ML score контракта'] == 0).sum()
non_zeros = (df1['ML score контракта'] != 0).sum()
if zeros == 0 and non_zeros > 0:
    print(f'   ✅ OK: {non_zeros} не-нулей, диапазон [{df1["ML score контракта"].min():.6f}, {df1["ML score контракта"].max():.6f}]')
else:
    print(f'   ❌ ПРОБЛЕМА: {zeros} нулей, {non_zeros} не-нулей')
    all_ok = False

# 2. Лист 01: Эмодзи в причинах
print('\n2. ЛИСТ 01: Эмодзи в Причина аномалии')
has_priority = df1['Причина аномалии'].str.contains('ПРИОРИТЕТ', na=False).any()
has_recommend = df1['Причина аномалии'].str.contains('Рекомендуется', na=False).any()
has_info = df1['Причина аномалии'].str.contains('Для справки', na=False).any()
if has_priority and has_recommend and has_info:
    print('   ✅ OK: Все типы эмодзи присутствуют (ПРИОРИТЕТ, Рекомендуется, Для справки)')
else:
    print(f'   ❌ ПРОБЛЕМА: ПРИОРИТЕТ={has_priority}, Рекомендуется={has_recommend}, Для справки={has_info}')
    all_ok = False

# 3. Лист 01: Стратегический
print('\n3. ЛИСТ 01: Стратегический')
if 'Стратегический' in df1.columns:
    dtype = df1['Стратегический'].dtype
    unique = sorted(df1['Стратегический'].unique())
    if dtype in ['int64', 'int32'] and all(v in [0, 1] for v in unique):
        print(f'   ✅ OK: Тип {dtype}, значения {unique}')
    else:
        print(f'   ❌ ПРОБЛЕМА: Тип {dtype}, значения {unique}')
        all_ok = False

# 4. Лист 02: ML Score
print('\n4. ЛИСТ 02: ML Score')
df2 = pd.read_excel(file, '02_Аномальные_каналы')
if 'ML score' in df2.columns:
    zeros = (df2['ML score'] == 0).sum()
    non_zeros = (df2['ML score'] != 0).sum()
    if non_zeros > 0:
        print(f'   ✅ OK: {non_zeros} не-нулей, диапазон [{df2["ML score"].min():.6f}, {df2["ML score"].max():.6f}]')
    else:
        print(f'   ❌ ПРОБЛЕМА: Все нули')
        all_ok = False

# 5. Лист 02: Булевы флаги
print('\n5. ЛИСТ 02: Булевы флаги')
flag_cols = ['Флаг_аномалия_аренды', 'Флаг_аномалия_канала', 'Флаг_фантомный']
flags_ok = True
for col in flag_cols:
    if col in df2.columns:
        dtype = df2[col].dtype
        if dtype not in ['int64', 'int32', 'float64']:
            print(f'   ❌ {col}: неправильный тип {dtype}')
            flags_ok = False
            all_ok = False
if flags_ok:
    print('   ✅ OK: Все флаги числовые')

# 6. Лист 03: Стратегический канал
print('\n6. ЛИСТ 03: Стратегический канал')
df3 = pd.read_excel(file, '03_Фантомные_каналы')
if 'Стратегический канал' in df3.columns:
    dtype = df3['Стратегический канал'].dtype
    unique = df3['Стратегический канал'].unique()
    has_bool = any(str(v) in ['True', 'False'] for v in unique if pd.notna(v))
    if dtype in ['int64', 'int32', 'float64'] and not has_bool:
        print(f'   ✅ OK: Тип {dtype}, значения {unique}')
    else:
        print(f'   ❌ ПРОБЛЕМА: Тип {dtype}, содержит True/False')
        all_ok = False

# 7. Лист 04: Стратегический
print('\n7. ЛИСТ 04: Стратегический')
df4 = pd.read_excel(file, '04_Межрег_убыт_контракты')
if 'Стратегический' in df4.columns:
    dtype = df4['Стратегический'].dtype
    unique = sorted(df4['Стратегический'].unique())
    has_text = df4['Стратегический'].astype(str).str.contains('Убыточный', na=False).any()
    if dtype in ['int64', 'int32'] and not has_text and all(v in [0, 1] for v in unique):
        print(f'   ✅ OK: Тип {dtype}, значения {unique}')
    else:
        print(f'   ❌ ПРОБЛЕМА: Тип {dtype}, содержит текст или неправильные значения')
        all_ok = False

# 8. Лист 05: Булевы флаги
print('\n8. ЛИСТ 05: Булевы флаги')
df5 = pd.read_excel(file, '05_Межрег_убыт_каналы')
flag_cols_5 = ['Флаг_межрегиональный', 'Флаг_межфилиальный']
flags_ok_5 = True
for col in flag_cols_5:
    if col in df5.columns:
        dtype = df5[col].dtype
        if dtype not in ['int64', 'int32', 'float64']:
            print(f'   ❌ {col}: неправильный тип {dtype}')
            flags_ok_5 = False
            all_ok = False
if flags_ok_5:
    print('   ✅ OK: Все флаги числовые')

print('\n' + '=' * 80)
if all_ok:
    print('✅✅✅ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ УСПЕШНО! ✅✅✅')
else:
    print('❌ ОБНАРУЖЕНЫ ПРОБЛЕМЫ')
print('=' * 80)
