import pandas as pd

# Читаем лист 01
df = pd.read_excel('output/v2/telecom_analysis_20260118_222504.xlsx', 
                   sheet_name='01_Аномальные_контракты', header=0)

print("=" * 80)
print("СТРУКТУРА ЛИСТА 01 (УПРОЩЁННАЯ СХЕМА)")
print("=" * 80)

print("\nКолонки листа 01:")
for i, col in enumerate(df.columns, 1):
    print(f"{i:2}. {col}")

print("\n" + "=" * 80)
print("ПРИМЕРЫ КОЛОНКИ 'ПРИОРИТЕТ' (с символами)")
print("=" * 80)
for i, val in enumerate(df['Приоритет'].head(5), 1):
    print(f"{i}. {val}")

print("\n" + "=" * 80)
print("ПРИМЕРЫ КОЛОНКИ 'ПРОБЛЕМА И ДЕЙСТВИЕ'")
print("=" * 80)
for i, text in enumerate(df['Проблема и действие'].head(3), 1):
    print(f"\n{i}. {text}")
    print("-" * 80)

print("\n" + "=" * 80)
print("СТАТИСТИКА")
print("=" * 80)
print(f"Всего контрактов: {len(df)}")
print(f"\nРаспределение по приоритетам:")
priority_counts = df['Приоритет'].value_counts()
for priority, count in priority_counts.items():
    print(f"  {priority}: {count}")
