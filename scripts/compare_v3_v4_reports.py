"""
Скрипт для детального сравнения отчётов v3 и v4.
"""

import pandas as pd
from pathlib import Path

# Пути к файлам
v3_file = Path("output/v2/analysis_report_20260116_051254.xlsx")
v4_file = Path("output/v2/telecom_analysis_20260116_232833.xlsx")

print("=" * 80)
print("СРАВНЕНИЕ ОТЧЁТОВ V3 VS V4")
print("=" * 80)

# Листы для сравнения
sheets = [
    "00_Качество_данных",
    "01_Аномальные_контракты",
    "02_Аномальные_каналы",
    "03_Фантомные_каналы",
    "04_Межрег_убыт_контракты",
    "05_Межрег_убыт_каналы"
]

for sheet_name in sheets:
    print(f"\n{'=' * 80}")
    print(f"ЛИСТ: {sheet_name}")
    print("=" * 80)
    
    try:
        v3_df = pd.read_excel(v3_file, sheet_name)
        v4_df = pd.read_excel(v4_file, sheet_name)
        
        print(f"\n📊 Структура:")
        print(f"  v3: {v3_df.shape[0]:,} строк × {v3_df.shape[1]} колонок")
        print(f"  v4: {v4_df.shape[0]:,} строк × {v4_df.shape[1]} колонок")
        print(f"  Δ:  {v4_df.shape[0] - v3_df.shape[0]:+,} строк, {v4_df.shape[1] - v3_df.shape[1]:+} колонок")
        
        # Сравнение колонок
        v3_cols = set(v3_df.columns)
        v4_cols = set(v4_df.columns)
        
        missing_in_v4 = v3_cols - v4_cols
        extra_in_v4 = v4_cols - v3_cols
        
        if missing_in_v4:
            print(f"\n❌ Отсутствует в v4: {missing_in_v4}")
        if extra_in_v4:
            print(f"\n➕ Лишнее в v4: {extra_in_v4}")
        
        # Специфичные проверки для каждого листа
        if sheet_name == "01_Аномальные_контракты":
            print(f"\n🔍 Детали листа 01:")
            
            if "Причина аномалии" in v3_df.columns:
                print(f"\n  Причины аномалий v3:")
                for reason, count in v3_df["Причина аномалии"].value_counts().head(5).items():
                    print(f"    - {reason}: {count}")
            
            if "Причина аномалии" in v4_df.columns:
                print(f"\n  Причины аномалий v4:")
                for reason, count in v4_df["Причина аномалии"].value_counts().head(5).items():
                    print(f"    - {reason}: {count}")
            
            if "ML score контракта" in v3_df.columns:
                ml_scores = v3_df["ML score контракта"].dropna()
                if len(ml_scores) > 0:
                    print(f"\n  ML score v3: min={ml_scores.min():.4f}, max={ml_scores.max():.4f}, mean={ml_scores.mean():.4f}")
        
        elif sheet_name == "02_Аномальные_каналы":
            print(f"\n🔍 Детали листа 02:")
            
            # Проверяем наличие колонок аномалий
            anomaly_cols = [col for col in v3_df.columns if "аномал" in col.lower()]
            if anomaly_cols:
                print(f"  Колонки аномалий в v3: {anomaly_cols}")
            
            anomaly_cols_v4 = [col for col in v4_df.columns if "аномал" in col.lower()]
            if anomaly_cols_v4:
                print(f"  Колонки аномалий в v4: {anomaly_cols_v4}")
        
        elif sheet_name == "03_Фантомные_каналы":
            print(f"\n🔍 Детали листа 03:")
            
            # Проверяем суммы
            if "Затраты (год), руб" in v3_df.columns:
                v3_total_cost = v3_df["Затраты (год), руб"].sum()
                print(f"  Суммарные затраты v3: {v3_total_cost:,.2f} руб")
            
            if "Затраты (год), руб" in v4_df.columns:
                v4_total_cost = v4_df["Затраты (год), руб"].sum()
                print(f"  Суммарные затраты v4: {v4_total_cost:,.2f} руб")
                
                if "Затраты (год), руб" in v3_df.columns:
                    diff = v4_total_cost - v3_total_cost
                    diff_pct = (diff / v3_total_cost * 100) if v3_total_cost != 0 else 0
                    print(f"  Разница: {diff:+,.2f} руб ({diff_pct:+.1f}%)")
        
        # Процент совпадения
        if v3_df.shape[0] > 0:
            match_pct = min(v3_df.shape[0], v4_df.shape[0]) / max(v3_df.shape[0], v4_df.shape[0]) * 100
            status = "✅" if match_pct >= 95 else "⚠️" if match_pct >= 85 else "❌"
            print(f"\n{status} Совпадение: {match_pct:.1f}%")
        
    except Exception as e:
        print(f"❌ Ошибка при обработке листа: {e}")

print("\n" + "=" * 80)
print("ИТОГОВАЯ СТАТИСТИКА")
print("=" * 80)

# Общая статистика
v3_xl = pd.ExcelFile(v3_file)
v4_xl = pd.ExcelFile(v4_file)

total_rows_v3 = sum(pd.read_excel(v3_xl, sheet).shape[0] for sheet in sheets)
total_rows_v4 = sum(pd.read_excel(v4_xl, sheet).shape[0] for sheet in sheets)

print(f"\nВсего строк:")
print(f"  v3: {total_rows_v3:,}")
print(f"  v4: {total_rows_v4:,}")
print(f"  Δ:  {total_rows_v4 - total_rows_v3:+,} ({(total_rows_v4 - total_rows_v3) / total_rows_v3 * 100:+.1f}%)")

overall_match = min(total_rows_v3, total_rows_v4) / max(total_rows_v3, total_rows_v4) * 100
print(f"\n📈 Общая эквивалентность: {overall_match:.1f}%")

print("\n" + "=" * 80)
