"""Проверка корректности логики убыточности."""
import pandas as pd

v4_file = 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL/output/v2/telecom_analysis_20260117_005109.xlsx'

print('=== ПРОВЕРКА ЛОГИКИ УБЫТОЧНОСТИ ===\n')

v4 = pd.read_excel(v4_file, '01_Аномальные_контракты')

# 1. Контракты с "Убыточный" должны иметь маржу < 0
print('1. Контракты с "Убыточный" в причине:')
unprofitable = v4[v4['Причина аномалии'].str.contains('Убыточный', na=False)]
print(f'   Всего: {len(unprofitable)}')

if len(unprofitable) > 0:
    min_margin = unprofitable['Маржа контракта (%)'].min()
    max_margin = unprofitable['Маржа контракта (%)'].max()
    print(f'   Маржа %: от {min_margin:.2%} до {max_margin:.2%}')
    
    # Проверяем что все < 0
    positive_margin = unprofitable[unprofitable['Маржа контракта (%)'] > 0]
    if len(positive_margin) > 0:
        print(f'   ❌ ОШИБКА: {len(positive_margin)} контрактов с положительной маржой!')
    else:
        print(f'   ✅ Все убыточные контракты имеют маржу < 0')

# 2. Контракты с низкой маржой (0-10%)
print('\n2. Контракты с "Низкая маржа":')
low_margin = v4[v4['Причина аномалии'].str.contains('Низкая маржа', na=False)]
print(f'   Всего: {len(low_margin)}')

if len(low_margin) > 0:
    min_margin = low_margin['Маржа контракта (%)'].min()
    max_margin = low_margin['Маржа контракта (%)'].max()
    print(f'   Маржа %: от {min_margin:.2%} до {max_margin:.2%}')
    
    # Проверяем диапазон 0-10%
    out_of_range = low_margin[(low_margin['Маржа контракта (%)'] < 0) | (low_margin['Маржа контракта (%)'] >= 10)]
    if len(out_of_range) > 0:
        print(f'   ⚠️ {len(out_of_range)} контрактов вне диапазона [0%, 10%)')
    else:
        print(f'   ✅ Все контракты в диапазоне [0%, 10%)')

# 3. Общая статистика по причинам
print('\n3. Распределение причин аномалий:')
reasons = v4['Причина аномалии'].value_counts()
for reason, count in reasons.head(5).items():
    short_reason = reason[:60] + '...' if len(reason) > 60 else reason
    print(f'   {count:2d} - {short_reason}')

print('\n=== ИТОГ ===')
errors = len(unprofitable[unprofitable['Маржа контракта (%)'] > 0]) if len(unprofitable) > 0 else 0
if errors == 0:
    print('✅ Логика убыточности работает корректно')
else:
    print(f'❌ Найдено {errors} ошибок')
