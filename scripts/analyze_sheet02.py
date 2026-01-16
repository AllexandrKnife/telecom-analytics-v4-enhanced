"""Анализ расхождений в листе 02."""
import sys
sys.path.insert(0, 'C:/Users/dkolchin/Desktop/MyWork/PandasAI_Project_v4_SQL')

from pathlib import Path
from analysis_v2.core.io import load_data
from analysis_v2.core.database import DuckDBManager
from analysis_v2.core.queries import AnalyticsQueries

print('=== АНАЛИЗ ЛИСТА 02: АНОМАЛЬНЫЕ КАНАЛЫ ===\n')

# Загружаем данные
db = DuckDBManager()
df = load_data(Path('input/13_Россия_01_11_25.xlsx'))
db.load_dataframe(df, 'raw_data')

# Создаём запросы
queries = AnalyticsQueries(db)

# Получаем статистику
print('Статистика по каналам:')
total = db.query_to_pandas('SELECT COUNT(*) as cnt FROM v_channels_enriched')
print(f'Всего каналов: {total["cnt"].iloc[0]:,}')

anomalous = db.query_to_pandas('SELECT COUNT(*) as cnt FROM v_anomalous_channels')
print(f'Аномальных каналов: {anomalous["cnt"].iloc[0]:,}')

# Проверяем флаги
flags_query = """
SELECT 
    SUM(CASE WHEN rent_anomaly_flag THEN 1 ELSE 0 END) as rent_anomaly,
    SUM(CASE WHEN has_negative_margin THEN 1 ELSE 0 END) as negative_margin,
    SUM(CASE WHEN is_phantom THEN 1 ELSE 0 END) as phantom,
    SUM(CASE WHEN is_interregional THEN 1 ELSE 0 END) as interregional,
    SUM(CASE WHEN avg_margin_pct < 5 THEN 1 ELSE 0 END) as low_margin
FROM v_channels_enriched
"""
flags = db.query_to_pandas(flags_query)

print('\nФлаги аномалий:')
print(f'  Арендные аномалии: {flags["rent_anomaly"].iloc[0]:,}')
print(f'  Отрицательная маржа: {flags["negative_margin"].iloc[0]:,}')
print(f'  Фантомные: {flags["phantom"].iloc[0]:,}')
print(f'  Межрегиональные: {flags["interregional"].iloc[0]:,}')
print(f'  Низкая маржа (<5%): {flags["low_margin"].iloc[0]:,}')

# Проверяем пересечения
overlap_query = """
SELECT 
    SUM(CASE WHEN rent_anomaly_flag AND has_negative_margin THEN 1 ELSE 0 END) as rent_and_margin,
    SUM(CASE WHEN rent_anomaly_flag OR has_negative_margin OR is_phantom OR is_interregional OR avg_margin_pct < 5 THEN 1 ELSE 0 END) as any_anomaly
FROM v_channels_enriched
"""
overlap = db.query_to_pandas(overlap_query)

print('\nПересечения:')
print(f'  Аренда И маржа: {overlap["rent_and_margin"].iloc[0]:,}')
print(f'  Любая аномалия (OR): {overlap["any_anomaly"].iloc[0]:,}')

print(f'\nРазница с v3 (1,295): {anomalous["cnt"].iloc[0] - 1295:+,}')

db.close()
print('\n✅ Анализ завершён')
