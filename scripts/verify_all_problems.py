"""Тщательная проверка всех указанных проблем."""
import pandas as pd

file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_010113.xlsx'

print('=' * 70)
print('ТЩАТЕЛЬНАЯ ПРОВЕРКА ВСЕХ ПРОБЛЕМ')
print('=' * 70)

# 1. Лист 01: ML Score контракта
print('\n1. ЛИСТ 01: ML Score контракта')
df1 = pd.read_excel(file, '01_Аномальные_контракты')
if 'ML score контракта' in df1.columns:
    zeros = (df1['ML score контракта'] == 0).sum()
    non_zeros = (df1['ML score контракта'] != 0).sum()
    print(f'   Нулей: {zeros}, Не-нулей: {non_zeros}')
    if zeros == len(df1):
        print('   ❌ ВСЕ ЗНАЧЕНИЯ = 0!')
    elif non_zeros > 0:
        print(f'   ✅ Есть реальные значения: [{df1["ML score контракта"].min():.6f}, {df1["ML score контракта"].max():.6f}]')
else:
    print('   ❌ Колонка отсутствует!')

# 2. Лист 01: Эмодзи в причинах аномалий
print('\n2. ЛИСТ 01: Эмодзи в Причина аномалии')
if 'Причина аномалии' in df1.columns:
    has_emoji = df1['Причина аномалии'].str.contains('🔴|🟡|ℹ️', na=False).any()
    if has_emoji:
        print('   ✅ Эмодзи присутствуют')
        emoji_count = df1['Причина аномалии'].str.contains('🔴|🟡|ℹ️', na=False).sum()
        print(f'   Строк с эмодзи: {emoji_count} из {len(df1)}')
    else:
        print('   ❌ ЭМОДЗИ ОТСУТСТВУЮТ!')
        print('   Примеры причин:')
        for reason in df1['Причина аномалии'].head(3):
            print(f'     - {reason[:80]}...')
else:
    print('   ❌ Колонка отсутствует!')

# 3. Лист 03: Стратегический канал
print('\n3. ЛИСТ 03: Стратегический канал (булевы значения)')
df3 = pd.read_excel(file, '03_Фантомные_каналы')
if 'Стратегический канал' in df3.columns:
    dtype = df3['Стратегический канал'].dtype
    unique = df3['Стратегический канал'].unique()
    print(f'   Тип: {dtype}')
    print(f'   Уникальные значения: {unique}')
    has_bool = any(str(v) in ['True', 'False'] for v in unique if pd.notna(v))
    if has_bool:
        print('   ❌ СОДЕРЖИТ True/False!')
    elif dtype in ['int64', 'int32', 'float64']:
        print('   ✅ Числовой тип')
    else:
        print(f'   ⚠️ Неожиданный тип: {dtype}')
else:
    print('   ❌ Колонка отсутствует!')

# 4. Лист 04: Убыточный
print('\n4. ЛИСТ 04: Проверка текстовых значений "Убыточный"')
df4 = pd.read_excel(file, '04_Межрег_убыт_контракты')
print(f'   Всего строк: {len(df4)}')
print(f'   Колонки: {list(df4.columns[:10])}...')

# Ищем колонки с текстом "Убыточный"
problem_cols = []
for col in df4.columns:
    if df4[col].dtype == 'object':
        has_ubytochny = df4[col].astype(str).str.contains('Убыточный', na=False).any()
        if has_ubytochny:
            count = df4[col].astype(str).str.contains('Убыточный', na=False).sum()
            problem_cols.append((col, count))

if problem_cols:
    print('   ❌ НАЙДЕНЫ ТЕКСТОВЫЕ ЗНАЧЕНИЯ "Убыточный":')
    for col, count in problem_cols:
        print(f'     - {col}: {count} строк')
        print(f'       Примеры: {df4[col].unique()[:3]}')
else:
    print('   ✅ Текст "Убыточный" не найден')

print('\n' + '=' * 70)
print('ИТОГ ПРОВЕРКИ')
print('=' * 70)
