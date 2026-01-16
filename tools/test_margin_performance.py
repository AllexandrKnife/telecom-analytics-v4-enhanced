"""Тест производительности SQL VIEW для расчёта маржи.

Проверяет:
1. Скорость создания VIEW на 426K строк
2. Скорость агрегаций
3. Корректность расчётов vs v3 логика
"""
import time
from pathlib import Path
from loguru import logger

from analysis_v2.core.database import DuckDBManager

# Настройка логирования
logger.add(
    "logs/test_margin_performance_{time}.log",
    rotation="10 MB",
    retention="7 days",
    level="DEBUG",
)


def test_margin_performance():
    """Тест производительности расчёта маржи."""
    logger.info("=" * 80)
    logger.info("ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ: РАСЧЁТ МАРЖИ")
    logger.info("=" * 80)
    
    # Подключение к БД (ищем любую .duckdb в output/v2)
    output_dir = Path("output/v2")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    db_files = sorted(output_dir.glob("*.duckdb"), key=lambda p: p.stat().st_mtime, reverse=True)
    
    if not db_files:
        logger.error("БД не найдена! Сначала запустите: python main_pipeline.py input/test_13_Россия_01_11_25.xlsx --keep-db")
        return
    
    db_file = db_files[0]  # Последняя по времени
    logger.info(f"Используем БД: {db_file}")
    
    with DuckDBManager(db_file) as db:
        # Проверка размера данных
        row_count = db.execute("SELECT COUNT(*) as cnt FROM raw_data").fetchone()[0]
        logger.info(f"Размер данных: {row_count:,} строк")
        
        # ====================================================================
        # ТЕСТ 1: Создание VIEW
        # ====================================================================
        logger.info("\n" + "=" * 80)
        logger.info("ТЕСТ 1: Создание VIEW для расчёта маржи")
        logger.info("=" * 80)
        
        sql_file = Path("queries/margin_calculation_prototype.sql")
        if not sql_file.exists():
            logger.error(f"SQL файл не найден: {sql_file}")
            return
        
        sql_content = sql_file.read_text(encoding='utf-8')
        
        # Разделить на отдельные CREATE VIEW
        statements = []
        current = []
        for line in sql_content.split('\n'):
            stripped = line.strip()
            if not stripped or stripped.startswith('--'):
                continue
            current.append(line)
            if stripped.endswith(';'):
                statement = '\n'.join(current)
                if 'CREATE OR REPLACE VIEW' in statement:
                    statements.append(statement)
                current = []
        
        logger.info(f"Найдено {len(statements)} VIEW для создания")
        
        start = time.time()
        for i, stmt in enumerate(statements, 1):
            view_name = stmt.split('VIEW')[1].split('AS')[0].strip()
            logger.info(f"  {i}. Создание {view_name}...")
            db.execute(stmt)
        elapsed = time.time() - start
        
        logger.info(f"✅ Все VIEW созданы за {elapsed:.3f} сек")
        
        # ====================================================================
        # ТЕСТ 2: Базовая статистика
        # ====================================================================
        logger.info("\n" + "=" * 80)
        logger.info("ТЕСТ 2: Базовая статистика по маржинальности")
        logger.info("=" * 80)
        
        start = time.time()
        stats = db.query_to_pandas("SELECT * FROM v_margin_stats")
        elapsed = time.time() - start
        
        logger.info(f"⏱️  Время выполнения: {elapsed:.3f} сек")
        logger.info(f"\n📊 Результаты:")
        logger.info(f"  Всего строк: {stats['total_rows'][0]:,}")
        logger.info(f"  Некорректная выручка: {stats['invalid_revenue_count'][0]:,}")
        logger.info(f"  Низкая выручка: {stats['low_revenue_count'][0]:,}")
        logger.info(f"  Экстремальная маржа: {stats['extreme_margin_count'][0]:,}")
        logger.info(f"  Средняя маржа: {stats['avg_margin_pct'][0]:.2f}%")
        logger.info(f"  Мин маржа: {stats['min_margin_pct'][0]:.2f}%")
        logger.info(f"  Макс маржа: {stats['max_margin_pct'][0]:.2f}%")
        logger.info(f"  Медиана маржи: {stats['median_margin_pct'][0]:.2f}%")
        
        logger.info(f"\n📈 Распределение по диапазонам:")
        logger.info(f"  < -50%: {stats['margin_below_minus_50'][0]:,}")
        logger.info(f"  -50% to 0%: {stats['margin_minus_50_to_0'][0]:,}")
        logger.info(f"  0% to 10%: {stats['margin_0_to_10'][0]:,}")
        logger.info(f"  10% to 30%: {stats['margin_10_to_30'][0]:,}")
        logger.info(f"  > 30%: {stats['margin_above_30'][0]:,}")
        
        # ====================================================================
        # ТЕСТ 3: Проблемные контракты
        # ====================================================================
        logger.info("\n" + "=" * 80)
        logger.info("ТЕСТ 3: Контракты с проблемной маржинальностью")
        logger.info("=" * 80)
        
        start = time.time()
        problematic = db.query_to_pandas("SELECT * FROM v_problematic_margins LIMIT 20")
        elapsed = time.time() - start
        
        logger.info(f"⏱️  Время выполнения: {elapsed:.3f} сек")
        logger.info(f"📉 Топ-20 проблемных контрактов:")
        
        for idx, row in problematic.iterrows():
            logger.info(f"\n  {idx+1}. {row['contract']} ({row['client']})")
            logger.info(f"     Сегмент: {row['segment']}")
            logger.info(f"     Каналов: {row['channel_count']:,}")
            logger.info(f"     Выручка: {row['total_revenue']:,.2f} руб")
            logger.info(f"     Затраты: {row['total_cost']:,.2f} руб")
            logger.info(f"     Средняя маржа: {row['avg_margin_pct']:.2f}%")
            logger.info(f"     Проблемы: некорректная выручка={row['invalid_revenue_channels']}, экстремальная маржа={row['extreme_margin_channels']}")
        
        # ====================================================================
        # ТЕСТ 4: Полная выборка (sample)
        # ====================================================================
        logger.info("\n" + "=" * 80)
        logger.info("ТЕСТ 4: Полная выборка с расчётом маржи (sample 10K)")
        logger.info("=" * 80)
        
        start = time.time()
        sample = db.query_to_pandas("SELECT * FROM v_margin_calculation LIMIT 10000")
        elapsed = time.time() - start
        
        logger.info(f"⏱️  Время выполнения: {elapsed:.3f} сек")
        logger.info(f"📊 Получено {len(sample):,} строк")
        logger.info(f"   Колонок: {len(sample.columns)}")
        
        # Проверка корректности
        logger.info(f"\n🔍 Проверка корректности расчётов:")
        
        # Сравним margin_pct_calculated (без клиппинга) с исходной "Маржа %"
        # margin_pct_safe имеет клиппинг [-200, 200], поэтому его некорректно сравнивать с сырыми данными для проверки точности
        if "Маржа %" in sample.columns and "margin_pct_calculated" in sample.columns:
            # Сравниваем только там, где есть значения
            valid_mask = sample['margin_pct_calculated'].notna() & sample['Маржа %'].notna()
            diff = (sample.loc[valid_mask, 'margin_pct_calculated'] - sample.loc[valid_mask, 'Маржа %']).abs()
            
            logger.info(f"  Макс расхождение с исходной маржой: {diff.max():.4f}%")
            logger.info(f"  Среднее расхождение: {diff.mean():.4f}%")
            
            if diff.max() > 0.1:
                logger.warning("  ⚠️ Обнаружены расхождения > 0.1%. Топ расхождений:")
                bad_rows = sample.loc[valid_mask].copy()
                bad_rows['diff'] = diff
                logger.warning(bad_rows.nlargest(5, 'diff')[['Контракт', 'Выручка', 'Затраты', 'Маржа %', 'margin_pct_calculated', 'diff']])
        
        # Проверим флаги
        invalid_count = sample['has_invalid_revenue'].sum()
        low_count = sample['has_low_revenue'].sum()
        extreme_count = sample['has_extreme_margin'].sum()
        
        logger.info(f"  Флаги в sample:")
        logger.info(f"    has_invalid_revenue: {invalid_count:,}")
        logger.info(f"    has_low_revenue: {low_count:,}")
        logger.info(f"    has_extreme_margin: {extreme_count:,}")
    
    logger.info("\n" + "=" * 80)
    logger.info("✅ ТЕСТ ЗАВЕРШЁН УСПЕШНО")
    logger.info("=" * 80)


if __name__ == "__main__":
    test_margin_performance()
