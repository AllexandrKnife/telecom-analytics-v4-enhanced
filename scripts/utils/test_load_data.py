"""Тестовый скрипт для проверки загрузки данных."""
from pathlib import Path
from loguru import logger

# Настройка логирования
logger.add(
    "logs/test_load_{time}.log",
    rotation="10 MB",
    retention="7 days",
    level="DEBUG",
)

from analysis_v2.core.io import load_data
from analysis_v2.config import business_rules as br

def main():
    """Главная функция."""
    logger.info("=" * 80)
    logger.info("ТЕСТ ЗАГРУЗКИ ДАННЫХ")
    logger.info("=" * 80)
    
    # Путь к тестовому файлу
    input_file = Path("input/test_13_Россия_01_11_25.xlsx")
    
    # Загрузка данных
    logger.info(f"Загрузка файла: {input_file}")
    df = load_data(input_file, use_cache=True, preprocess=True)
    
    # Информация о данных
    logger.info(f"\n📊 Размер: {len(df):,} строк × {len(df.columns)} колонок")
    
    # Проверка ключевых колонок
    logger.info(f"\n🔍 Проверка ключевых колонок:")
    key_cols = [
        br.COL_DATE,
        br.COL_CONTRACT,
        br.COL_CHANNEL,
        br.COL_CLIENT_NAME,
        br.COL_REVENUE,
        br.COL_COST,
        br.COL_MARGIN_RUB,
        br.COL_MARGIN_PCT,
    ]
    
    for col in key_cols:
        if col in df.columns:
            logger.info(f"  ✅ {col}")
        else:
            logger.error(f"  ❌ {col} - НЕ НАЙДЕНА!")
    
    # Статистика по финансовым колонкам
    logger.info(f"\n📈 Статистика по финансовым колонкам:")
    
    if br.COL_REVENUE in df.columns:
        revenue_stats = df[br.COL_REVENUE].describe()
        logger.info(f"\n  {br.COL_REVENUE}:")
        logger.info(f"    Min:    {df[br.COL_REVENUE].min():,.2f}")
        logger.info(f"    Max:    {df[br.COL_REVENUE].max():,.2f}")
        logger.info(f"    Mean:   {df[br.COL_REVENUE].mean():,.2f}")
        logger.info(f"    Median: {df[br.COL_REVENUE].median():,.2f}")
    
    if br.COL_COST in df.columns:
        logger.info(f"\n  {br.COL_COST}:")
        logger.info(f"    Min:    {df[br.COL_COST].min():,.2f}")
        logger.info(f"    Max:    {df[br.COL_COST].max():,.2f}")
        logger.info(f"    Mean:   {df[br.COL_COST].mean():,.2f}")
        logger.info(f"    Median: {df[br.COL_COST].median():,.2f}")
    
    if br.COL_MARGIN_PCT in df.columns:
        logger.info(f"\n  {br.COL_MARGIN_PCT}:")
        logger.info(f"    Min:    {df[br.COL_MARGIN_PCT].min():,.2f}%")
        logger.info(f"    Max:    {df[br.COL_MARGIN_PCT].max():,.2f}%")
        logger.info(f"    Mean:   {df[br.COL_MARGIN_PCT].mean():,.2f}%")
        logger.info(f"    Median: {df[br.COL_MARGIN_PCT].median():,.2f}%")
        logger.info(f"    Type:   {df[br.COL_MARGIN_PCT].dtype}")
    
    # Проверка отрицательных значений
    logger.info(f"\n⚠️  Проверка проблемных значений:")
    
    if br.COL_REVENUE in df.columns:
        negative_revenue = df.filter(df[br.COL_REVENUE] < 0)
        logger.info(f"  Отрицательная выручка: {len(negative_revenue):,} строк")
    
    if br.COL_COST in df.columns:
        negative_cost = df.filter(df[br.COL_COST] < 0)
        if len(negative_cost) > 0:
            logger.error(f"  ❌ Отрицательные затраты: {len(negative_cost):,} строк (КРИТИЧНО!)")
        else:
            logger.info(f"  ✅ Отрицательные затраты: 0 строк")
    
    # Фантомные каналы
    if br.COL_REVENUE in df.columns and br.COL_COST in df.columns:
        phantoms = df.filter(
            (df[br.COL_REVENUE] == 0) & (df[br.COL_COST] > 0)
        )
        logger.info(f"  Фантомные каналы: {len(phantoms):,} строк")
        if len(phantoms) > 0:
            total_loss = phantoms[br.COL_COST].sum()
            logger.warning(f"    Суммарный убыток: {total_loss:,.2f} руб")
    
    logger.info(f"\n✅ Тест завершён успешно!")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()
