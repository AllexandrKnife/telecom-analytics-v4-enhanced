"""Тестовый скрипт для проверки работы с DuckDB."""
from pathlib import Path
from loguru import logger

# Настройка логирования
logger.add(
    "logs/test_duckdb_{time}.log",
    rotation="10 MB",
    retention="7 days",
    level="DEBUG",
)

from analysis_v2.core.database import create_database, DuckDBManager
from analysis_v2.config import business_rules as br


def main():
    """Главная функция."""
    logger.info("=" * 80)
    logger.info("ТЕСТ DUCKDB")
    logger.info("=" * 80)
    
    # Путь к тестовому файлу
    input_file = Path("input/test_13_Россия_01_11_25.xlsx")
    db_file = Path("data/test_analysis.duckdb")
    
    # Создать БД
    logger.info(f"\n📂 Создание БД из файла: {input_file.name}")
    db = create_database(input_file, db_file, use_parquet_cache=True)
    
    # Проверка таблиц
    logger.info(f"\n📋 Список таблиц:")
    tables = db.list_tables()
    for table in tables:
        logger.info(f"  - {table}")
    
    # Простой SQL запрос
    logger.info(f"\n🔍 Тест SQL запроса:")
    query = f"""
    SELECT 
        COUNT(*) as total_rows,
        COUNT(DISTINCT "{br.COL_CONTRACT}") as unique_contracts,
        COUNT(DISTINCT "{br.COL_CHANNEL}") as unique_channels,
        SUM("{br.COL_REVENUE}") as total_revenue,
        SUM("{br.COL_COST}") as total_cost
    FROM raw_data
    """
    
    result = db.query_to_pandas(query)
    logger.info(f"\n  Результат:")
    logger.info(f"    Всего строк: {result['total_rows'][0]:,}")
    logger.info(f"    Уникальных контрактов: {result['unique_contracts'][0]:,}")
    logger.info(f"    Уникальных каналов: {result['unique_channels'][0]:,}")
    logger.info(f"    Общая выручка: {result['total_revenue'][0]:,.2f} руб")
    logger.info(f"    Общие затраты: {result['total_cost'][0]:,.2f} руб")
    
    # Фантомные каналы через SQL
    logger.info(f"\n👻 Поиск фантомных каналов через SQL:")
    phantom_query = f"""
    SELECT 
        COUNT(*) as phantom_count,
        SUM("{br.COL_COST}") as total_loss
    FROM raw_data
    WHERE "{br.COL_REVENUE}" = 0 AND "{br.COL_COST}" > 0
    """
    
    phantom_result = db.query_to_pandas(phantom_query)
    logger.info(f"  Фантомных каналов: {phantom_result['phantom_count'][0]:,}")
    logger.info(f"  Суммарный убыток: {phantom_result['total_loss'][0]:,.2f} руб")
    
    # Топ-10 убыточных контрактов
    logger.info(f"\n📉 Топ-10 убыточных контрактов:")
    top_loss_query = f"""
    SELECT 
        "{br.COL_CONTRACT}" as contract,
        "{br.COL_CLIENT_NAME}" as client,
        SUM("{br.COL_REVENUE}") as revenue,
        SUM("{br.COL_COST}") as cost,
        SUM("{br.COL_MARGIN_RUB}") as margin
    FROM raw_data
    GROUP BY "{br.COL_CONTRACT}", "{br.COL_CLIENT_NAME}"
    HAVING SUM("{br.COL_MARGIN_RUB}") < 0
    ORDER BY margin ASC
    LIMIT 10
    """
    
    top_loss = db.query_to_pandas(top_loss_query)
    for idx, row in top_loss.iterrows():
        logger.info(f"  {idx+1}. {row['contract']} ({row['client']})")
        logger.info(f"     Выручка: {row['revenue']:,.2f}, Затраты: {row['cost']:,.2f}, Убыток: {row['margin']:,.2f}")
    
    # Закрыть соединение
    db.close()
    
    logger.info(f"\n✅ Тест завершён успешно!")
    logger.info(f"📁 БД сохранена: {db_file}")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()
