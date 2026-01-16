"""Тестовый скрипт для проверки аналитических SQL запросов."""
from pathlib import Path
from loguru import logger

# Настройка логирования
logger.add(
    "logs/test_queries_{time}.log",
    rotation="10 MB",
    retention="7 days",
    level="DEBUG",
)

from analysis_v2.core.database import DuckDBManager
from analysis_v2.core.queries import AnalyticsQueries


def main():
    """Главная функция."""
    logger.info("=" * 80)
    logger.info("ТЕСТ АНАЛИТИЧЕСКИХ SQL ЗАПРОСОВ")
    logger.info("=" * 80)
    
    # Подключение к БД
    db_file = Path("data/test_analysis.duckdb")
    
    if not db_file.exists():
        logger.error(f"БД не найдена: {db_file}")
        logger.info("Сначала запустите: python test_duckdb.py")
        return
    
    logger.info(f"\n📂 Подключение к БД: {db_file}")
    
    with DuckDBManager(db_file) as db:
        # Создать объект для запросов
        queries = AnalyticsQueries(db)
        
        # ====================================================================
        # 1. ОБЩАЯ СТАТИСТИКА
        # ====================================================================
        logger.info(f"\n" + "=" * 80)
        logger.info("1. ОБЩАЯ СТАТИСТИКА")
        logger.info("=" * 80)
        
        stats = queries.get_basic_stats()
        logger.info(f"\n📊 Базовая статистика:")
        logger.info(f"  Всего строк: {stats['total_rows'][0]:,}")
        logger.info(f"  Уникальных контрактов: {stats['unique_contracts'][0]:,}")
        logger.info(f"  Уникальных каналов: {stats['unique_channels'][0]:,}")
        logger.info(f"  Уникальных клиентов: {stats['unique_clients'][0]:,}")
        logger.info(f"  Период: {stats['date_from'][0]} — {stats['date_to'][0]}")
        logger.info(f"  Общая выручка: {stats['total_revenue'][0]:,.2f} руб")
        logger.info(f"  Общие затраты: {stats['total_cost'][0]:,.2f} руб")
        logger.info(f"  Общая маржа: {stats['total_margin'][0]:,.2f} руб")
        logger.info(f"  Средняя маржа %: {stats['avg_margin_pct'][0]:.2f}%")
        
        # ====================================================================
        # 2. ФАНТОМНЫЕ КАНАЛЫ
        # ====================================================================
        logger.info(f"\n" + "=" * 80)
        logger.info("2. ФАНТОМНЫЕ КАНАЛЫ")
        logger.info("=" * 80)
        
        phantom_stats = queries.get_phantom_stats()
        logger.info(f"\n👻 Статистика:")
        logger.info(f"  Количество: {phantom_stats['phantom_count'][0]:,}")
        logger.info(f"  Контрактов: {phantom_stats['phantom_contracts'][0]:,}")
        logger.info(f"  Суммарный убыток: {phantom_stats['total_loss'][0]:,.2f} руб")
        logger.info(f"  Средний убыток: {phantom_stats['avg_loss'][0]:,.2f} руб")
        logger.info(f"  Мин убыток: {phantom_stats['min_loss'][0]:,.2f} руб")
        logger.info(f"  Макс убыток: {phantom_stats['max_loss'][0]:,.2f} руб")
        
        phantom_regions = queries.get_phantom_by_region()
        logger.info(f"\n📍 Топ-5 регионов по убыткам:")
        for idx, row in phantom_regions.head(5).iterrows():
            logger.info(f"  {idx+1}. {row['cost_region']} ({row['cost_branch']})")
            logger.info(f"     Каналов: {row['phantom_count']:,}, Убыток: {row['total_loss']:,.2f} руб")
        
        # ====================================================================
        # 3. УБЫТОЧНЫЕ КОНТРАКТЫ
        # ====================================================================
        logger.info(f"\n" + "=" * 80)
        logger.info("3. УБЫТОЧНЫЕ КОНТРАКТЫ")
        logger.info("=" * 80)
        
        loss_contracts = queries.get_loss_contracts()
        logger.info(f"\n📉 Всего убыточных контрактов: {len(loss_contracts):,}")
        logger.info(f"  Суммарный убыток: {loss_contracts['total_margin'].sum():,.2f} руб")
        
        logger.info(f"\n📉 Топ-10 убыточных контрактов:")
        for idx, row in loss_contracts.head(10).iterrows():
            logger.info(f"  {idx+1}. {row['contract']} ({row['client']})")
            logger.info(f"     Выручка: {row['total_revenue']:,.2f}, Затраты: {row['total_cost']:,.2f}")
            logger.info(f"     Убыток: {row['total_margin']:,.2f} руб, Маржа: {row['avg_margin_pct']:.2f}%")
        
        # ====================================================================
        # 4. МЕЖРЕГИОНАЛЬНЫЕ КОНТРАКТЫ
        # ====================================================================
        logger.info(f"\n" + "=" * 80)
        logger.info("4. МЕЖРЕГИОНАЛЬНЫЕ КОНТРАКТЫ")
        logger.info("=" * 80)
        
        interregional = queries.get_interregional_contracts()
        logger.info(f"\n🌍 Всего межрегиональных контрактов: {len(interregional):,}")
        
        interregional_loss = queries.get_interregional_loss()
        logger.info(f"  Из них убыточных: {len(interregional_loss):,}")
        logger.info(f"  Суммарный убыток: {interregional_loss['total_margin'].sum():,.2f} руб")
        
        if len(interregional_loss) > 0:
            logger.info(f"\n📉 Топ-5 убыточных межрегиональных:")
            for idx, row in interregional_loss.head(5).iterrows():
                logger.info(f"  {idx+1}. {row['contract']} ({row['client']})")
                logger.info(f"     Затраты: {row['cost_region']} → Выручка: {row['revenue_region']}")
                logger.info(f"     Убыток: {row['total_margin']:,.2f} руб")
        
        # ====================================================================
        # 5. КАЧЕСТВО ДАННЫХ
        # ====================================================================
        logger.info(f"\n" + "=" * 80)
        logger.info("5. КАЧЕСТВО ДАННЫХ")
        logger.info("=" * 80)
        
        duplicates = queries.get_duplicates()
        logger.info(f"\n🔍 Дубликаты: {len(duplicates):,}")
        if len(duplicates) > 0:
            logger.warning(f"  ⚠️ Найдены дубликаты! Требуется проверка.")
            logger.info(f"  Топ-3 дубликата:")
            for idx, row in duplicates.head(3).iterrows():
                logger.info(f"    {idx+1}. {row['Контракт']} / {row['Канал']}")
                logger.info(f"       Повторов: {row['duplicate_count']}, Выручка: {row['total_revenue']:,.2f}")
        
        missing = queries.get_missing_values()
        logger.info(f"\n❓ Пропущенные значения:")
        for idx, row in missing.iterrows():
            if row['missing_count'] > 0:
                logger.info(f"  {row['column_name']}: {row['missing_count']:,}")
        
        # ====================================================================
        # 6. ВРЕМЕННЫЕ ТРЕНДЫ
        # ====================================================================
        logger.info(f"\n" + "=" * 80)
        logger.info("6. ВРЕМЕННЫЕ ТРЕНДЫ")
        logger.info("=" * 80)
        
        trends = queries.get_monthly_trends()
        logger.info(f"\n📈 Динамика по месяцам:")
        for idx, row in trends.iterrows():
            logger.info(f"  {row['month'].strftime('%Y-%m')}: "
                       f"Выручка {row['revenue']:,.0f}, "
                       f"Затраты {row['cost']:,.0f}, "
                       f"Маржа {row['margin']:,.0f} ({row['avg_margin_pct']:.2f}%)")
    
    logger.info(f"\n✅ Тест завершён успешно!")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()
