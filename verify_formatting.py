import pandas as pd

# Читаем лист 01
df = pd.read_excel('output/v2/telecom_analysis_20260118_223823.xlsx', 
                   sheet_name='01_Аномальные_контракты', header=0)

print("Проверка контрактов SRV22000 и SRV22300:")
print("=" * 50)

# Проверяем SRV22000
srv22000_row = df[df['Контракт'] == 'SRV22000']
if not srv22000_row.empty:
    priority = srv22000_row['Приоритет'].iloc[0]
    print(f"SRV22000: Приоритет = '{priority}'")
    print(f"  Содержит 'Критический': {'Критический' in priority}")
    print(f"  Должен выделяться красным: {'Критический' in priority}")

# Проверяем SRV22300  
srv22300_row = df[df['Контракт'] == 'SRV22300']
if not srv22300_row.empty:
    priority = srv22300_row['Приоритет'].iloc[0]
    print(f"\nSRV22300: Приоритет = '{priority}'")
    print(f"  Содержит 'Критический': {'Критический' in priority}")
    print(f"  Должен выделяться красным: {'Критический' in priority}")

print("\n" + "=" * 50)
print("Статистика по приоритетам:")
priority_counts = df['Приоритет'].value_counts()
for priority, count in priority_counts.items():
    color = ""
    if "Критический" in priority:
        color = "🔴 (красный фон)"
    elif "Высокий" in priority:
        color = "🟡 (жёлтый фон)"
    elif "Средний" in priority:
        color = "🟢 (зелёный фон)"
    
    print(f"  {priority}: {count} {color}")

print(f"\nВсего контрактов: {len(df)}")
print("\nТеперь условное форматирование ищет 'Критический' в ячейках '■ Критический'")
print("Это должно гарантировать красное выделение для всех критических контрактов,")
print("включая SRV22000 и SRV22300.")