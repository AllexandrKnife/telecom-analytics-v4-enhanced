"""Скрипт для первичного исследования данных."""
from pathlib import Path
import pandas as pd

# Путь к тестовому файлу
input_file = Path("input/test_13_Россия_01_11_25.xlsx")

print(f"📂 Загрузка файла: {input_file}")
df = pd.read_excel(input_file)

print(f"\n📊 Размер данных: {df.shape[0]} строк × {df.shape[1]} колонок")

print(f"\n📋 Колонки ({len(df.columns)}):")
for i, col in enumerate(df.columns, 1):
    print(f"  {i:2d}. {col}")

print(f"\n🔍 Типы данных:")
print(df.dtypes)

print(f"\n📈 Первые 5 строк:")
print(df.head())

print(f"\n📉 Статистика по числовым колонкам:")
print(df.describe())

print(f"\n❓ Пропущенные значения:")
missing = df.isnull().sum()
if missing.any():
    print(missing[missing > 0])
else:
    print("  Нет пропущенных значений")

print(f"\n✅ Исследование завершено!")
