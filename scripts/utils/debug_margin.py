"""Детальная проверка расхождения маржи."""
from pathlib import Path
from loguru import logger

from analysis_v2.core.database import DuckDBManager

logger.add("logs/debug_margin_{time}.log", level="DEBUG")


def debug_margin_discrepancy():
    """Детальная проверка расхождения."""
    logger.info("=" * 80)
    logger.info("ДЕТАЛЬНАЯ ПРОВЕРКА РАСХОЖДЕНИЯ МАРЖИ")
    logger.info("=" * 80)
    
    db_files = sorted(Path("output/v2").glob("*.duckdb"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not db_files:
        logger.error("БД не найдена!")
        return
    
    with DuckDBManager(db_files[0]) as db:
        # Получить 10 строк с наибольшим расхождением
        query = """
        SELECT 
            "Контракт",
            "Канал",
            "Наименование клиента",
            "Выручка",
            "Затраты",
            "Маржа" as margin_rub_original,
            "Маржа %" as margin_pct_original,
            ("Выручка" - "Затраты") as margin_rub_calculated,
            CASE
                WHEN "Выручка" IS NULL OR "Затраты" IS NULL THEN NULL
                WHEN "Выручка" <= 0 THEN NULL
                WHEN "Выручка" <= 1000 THEN NULL
                ELSE (("Выручка" - "Затраты") / "Выручка") * 100
            END as margin_pct_calculated,
            ABS(
                "Маржа %" - 
                CASE
                    WHEN "Выручка" IS NULL OR "Затраты" IS NULL THEN NULL
                    WHEN "Выручка" <= 0 THEN NULL
                    WHEN "Выручка" <= 1000 THEN NULL
                    ELSE (("Выручка" - "Затраты") / "Выручка") * 100
                END
            ) as discrepancy
        FROM raw_data
        WHERE "Выручка" > 1000  -- Только валидные для расчёта
        ORDER BY discrepancy DESC NULLS LAST
        LIMIT 10
        """
        
        df = db.query_to_pandas(query)
        
        logger.info("\n📊 Топ-10 строк с наибольшим расхождением:\n")
        
        for idx, row in df.iterrows():
            logger.info(f"\n{idx+1}. Контракт: {row['Контракт']}, Канал: {row['Канал']}")
            logger.info(f"   Клиент: {row['Наименование клиента']}")
            logger.info(f"   Выручка: {row['Выручка']:,.2f} руб")
            logger.info(f"   Затраты: {row['Затраты']:,.2f} руб")
            logger.info(f"   Маржа (руб) исходная: {row['margin_rub_original']:,.2f} руб")
            logger.info(f"   Маржа (руб) расчётная: {row['margin_rub_calculated']:,.2f} руб")
            logger.info(f"   Маржа (%) исходная: {row['margin_pct_original']:.4f}%")
            logger.info(f"   Маржа (%) расчётная: {row['margin_pct_calculated']:.4f}%")
            logger.info(f"   ⚠️ РАСХОЖДЕНИЕ: {row['discrepancy']:.4f}%")
            
            # Проверка формулы
            if row['Выручка'] > 0:
                manual_calc = ((row['Выручка'] - row['Затраты']) / row['Выручка']) * 100
                logger.info(f"   Ручной расчёт: {manual_calc:.4f}%")
        
        # Проверим также строки БЕЗ расхождения
        logger.info("\n" + "=" * 80)
        logger.info("📊 Строки БЕЗ расхождения (для сравнения):\n")
        
        query_good = """
        SELECT 
            "Контракт",
            "Выручка",
            "Затраты",
            "Маржа %" as margin_pct_original,
            (("Выручка" - "Затраты") / "Выручка") * 100 as margin_pct_calculated,
            ABS("Маржа %" - (("Выручка" - "Затраты") / "Выручка") * 100) as discrepancy
        FROM raw_data
        WHERE "Выручка" > 1000
        ORDER BY discrepancy ASC
        LIMIT 5
        """
        
        df_good = db.query_to_pandas(query_good)
        
        for idx, row in df_good.iterrows():
            logger.info(f"\n{idx+1}. Контракт: {row['Контракт']}")
            logger.info(f"   Выручка: {row['Выручка']:,.2f} руб")
            logger.info(f"   Затраты: {row['Затраты']:,.2f} руб")
            logger.info(f"   Маржа (%) исходная: {row['margin_pct_original']:.4f}%")
            logger.info(f"   Маржа (%) расчётная: {row['margin_pct_calculated']:.4f}%")
            logger.info(f"   ✅ Расхождение: {row['discrepancy']:.4f}%")
    
    logger.info("\n" + "=" * 80)
    logger.info("✅ ПРОВЕРКА ЗАВЕРШЕНА")
    logger.info("=" * 80)


if __name__ == "__main__":
    debug_margin_discrepancy()
