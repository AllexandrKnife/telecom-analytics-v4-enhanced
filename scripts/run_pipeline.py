"""Главный ETL-пайплайн для анализа телеком-данных.

Архитектура: Excel → DuckDB → SQL Queries → Excel Reports
"""
from pathlib import Path
from datetime import datetime
from typing import Optional
from loguru import logger

from analysis_v2.core.database import create_database, DuckDBManager
from analysis_v2.core.queries import AnalyticsQueries


def run_full_analysis(
    input_xlsx: Path | str,
    output_dir: Path | str = "output/v2",
    *,
    db_path: Optional[Path | str] = None,
    use_cache: bool = True,
    keep_db: bool = False,
) -> dict:
    """Запустить полный анализ телеком-данных.
    
    Этапы:
    1. Загрузка Excel → DuckDB
    2. Выполнение SQL запросов
    3. Генерация Excel отчётов (TODO)
    
    Args:
        input_xlsx: Путь к входному Excel файлу
        output_dir: Директория для выходных файлов
        db_path: Путь к файлу БД (если None, используется временная БД)
        use_cache: Использовать Parquet кеш для быстрой загрузки
        keep_db: Сохранить БД после анализа (для отладки)
        
    Returns:
        Словарь с результатами анализа и путями к файлам
    """
    input_xlsx = Path(input_xlsx)
    output_dir = Path(output_dir)
    
    # Создать директорию для выходных файлов
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Настройка логирования
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = output_dir / f"analysis_{timestamp}.log"
    logger.add(
        log_file,
        rotation="10 MB",
        retention="30 days",
        level="DEBUG",
    )
    
    logger.info("=" * 80)
    logger.info("ЗАПУСК ПОЛНОГО АНАЛИЗА ТЕЛЕКОМ-ДАННЫХ")
    logger.info("=" * 80)
    logger.info(f"Входной файл: {input_xlsx}")
    logger.info(f"Выходная директория: {output_dir}")
    logger.info(f"Время запуска: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Определить путь к БД
    if db_path is None:
        if keep_db:
            db_path = output_dir / f"analysis_{timestamp}.duckdb"
        else:
            db_path = ":memory:"  # Временная БД в памяти
    else:
        db_path = Path(db_path)
    
    results = {
        "input_file": str(input_xlsx),
        "output_dir": str(output_dir),
        "timestamp": timestamp,
        "log_file": str(log_file),
        "db_file": str(db_path) if db_path != ":memory:" else None,
    }
    
    try:
        # ====================================================================
        # ЭТАП 1: ЗАГРУЗКА ДАННЫХ В DUCKDB
        # ====================================================================
        logger.info("\n" + "=" * 80)
        logger.info("ЭТАП 1: ЗАГРУЗКА ДАННЫХ В DUCKDB")
        logger.info("=" * 80)
        
        db = create_database(input_xlsx, db_path, use_parquet_cache=use_cache)
        
        # Получить информацию о таблице
        info = db.get_table_info("raw_data")
        results["row_count"] = info["row_count"]
        results["column_count"] = info["column_count"]
        
        logger.info(f"✅ Данные загружены: {info['row_count']:,} строк × {info['column_count']} колонок")
        
        # ====================================================================
        # ЭТАП 2: ВЫПОЛНЕНИЕ SQL ЗАПРОСОВ
        # ====================================================================
        logger.info("\n" + "=" * 80)
        logger.info("ЭТАП 2: ВЫПОЛНЕНИЕ SQL ЗАПРОСОВ")
        logger.info("=" * 80)
        
        queries = AnalyticsQueries(db)
        
        # Базовая статистика
        logger.info("\n📊 Базовая статистика:")
        stats = queries.get_basic_stats()
        results["total_revenue"] = float(stats["total_revenue"][0])
        results["total_cost"] = float(stats["total_cost"][0])
        results["total_margin"] = float(stats["total_margin"][0])
        results["avg_margin_pct"] = float(stats["avg_margin_pct"][0])
        
        logger.info(f"  Выручка: {results['total_revenue']:,.2f} руб")
        logger.info(f"  Затраты: {results['total_cost']:,.2f} руб")
        logger.info(f"  Маржа: {results['total_margin']:,.2f} руб ({results['avg_margin_pct']:.2f}%)")
        
        # Фантомные каналы
        logger.info("\n👻 Фантомные каналы:")
        phantom_stats = queries.get_phantom_stats()
        results["phantom_count"] = int(phantom_stats["phantom_count"][0])
        results["phantom_loss"] = float(phantom_stats["total_loss"][0])
        
        logger.info(f"  Количество: {results['phantom_count']:,}")
        logger.info(f"  Убыток: {results['phantom_loss']:,.2f} руб")
        
        # Убыточные контракты
        logger.info("\n📉 Убыточные контракты:")
        loss_contracts = queries.get_loss_contracts()
        results["loss_contracts_count"] = len(loss_contracts)
        results["loss_contracts_total"] = float(loss_contracts["total_margin"].sum())
        
        logger.info(f"  Количество: {results['loss_contracts_count']:,}")
        logger.info(f"  Убыток: {results['loss_contracts_total']:,.2f} руб")
        
        # Межрегиональные убыточные
        logger.info("\n🌍 Межрегиональные убыточные:")
        interregional_loss = queries.get_interregional_loss()
        results["interregional_loss_count"] = len(interregional_loss)
        results["interregional_loss_total"] = float(interregional_loss["total_margin"].sum())
        
        logger.info(f"  Количество: {results['interregional_loss_count']:,}")
        logger.info(f"  Убыток: {results['interregional_loss_total']:,.2f} руб")
        
        # Дубликаты
        logger.info("\n🔍 Качество данных:")
        duplicates = queries.get_duplicates()
        results["duplicates_count"] = len(duplicates)
        
        if results["duplicates_count"] > 0:
            logger.warning(f"  ⚠️ Дубликаты: {results['duplicates_count']:,}")
        else:
            logger.info(f"  ✅ Дубликаты: 0")
        
        # ====================================================================
        # ЭТАП 2.5: ML-ДЕТЕКЦИЯ АНОМАЛИЙ КОНТРАКТОВ
        # ====================================================================
        logger.info("\n" + "=" * 80)
        logger.info("ЭТАП 2.5: ML-ДЕТЕКЦИЯ АНОМАЛИЙ КОНТРАКТОВ")
        logger.info("=" * 80)
        
        from analysis_v2.ml.anomaly_detection import detect_contract_anomalies
        
        contracts_summary = queries.get_contracts_summary()
        if not contracts_summary.empty:
            # Используем улучшенную ML-детекцию с динамическим contamination
            # raw_data передаём для расчёта волатильности выручки
            contracts_with_anomalies = detect_contract_anomalies(
                contracts_summary, 
                raw_data=None,  # Можно передать db.query_to_pandas("SELECT * FROM raw_data") для волатильности
                use_cached_model=True
            )
            db.load_dataframe(contracts_with_anomalies, "contracts_with_anomalies", if_exists="replace")
            logger.info("✅ ML-детекция контрактов завершена")
        
        # ====================================================================
        # ЭТАП 2.6: ДЕТЕКЦИЯ АНОМАЛИЙ АРЕНДЫ КАНАЛОВ (СТАТИСТИКА + ML)
        # ====================================================================
        logger.info("\n" + "=" * 80)
        logger.info("ЭТАП 2.6: ДЕТЕКЦИЯ АНОМАЛИЙ АРЕНДЫ КАНАЛОВ")
        logger.info("=" * 80)
        
        from analysis_v2.ml.rent_anomaly_detection import detect_rent_anomalies_combined
        
        channels_enriched = queries.get_channels_enriched()
        if not channels_enriched.empty:
            channels_with_rent_anomalies = detect_rent_anomalies_combined(
                channels_enriched,
                min_cost_threshold=50_000,
                contamination=0.02
            )
            db.load_dataframe(channels_with_rent_anomalies, "channels_with_rent_anomalies", if_exists="replace")
            logger.info("✅ Детекция аномалий аренды завершена")
        
        # ====================================================================
        # ЭТАП 3: ГЕНЕРАЦИЯ EXCEL ОТЧЁТОВ
        # ====================================================================
        logger.info("\n" + "=" * 80)
        logger.info("ЭТАП 3: ГЕНЕРАЦИЯ EXCEL ОТЧЁТОВ")
        logger.info("=" * 80)
        
        from analysis_v2.reports.excel_reporter import generate_excel_report
        
        # ИСПРАВЛЕНО: Передаём ВСЕ контракты с ML scores (не только аномальные)
        anomalous_ml = None
        if not contracts_with_anomalies.empty:
            anomalous_ml = contracts_with_anomalies.copy()
            ml_anomalies_count = (contracts_with_anomalies["is_contract_anomaly"] == 1).sum()
            logger.info(f"ML-детекция: {len(anomalous_ml)} контрактов проверено, {ml_anomalies_count} аномальных")
        
        excel_file = generate_excel_report(
            queries, 
            output_dir, 
            timestamp,
            ml_anomalous_contracts=anomalous_ml
        )
        results["excel_report"] = str(excel_file)
        
        logger.info(f"✅ Excel отчёт создан: {excel_file.name}")
        
        # ====================================================================
        # ЗАВЕРШЕНИЕ
        # ====================================================================
        logger.info("\n" + "=" * 80)
        logger.info("✅ АНАЛИЗ ЗАВЕРШЁН УСПЕШНО")
        logger.info("=" * 80)
        logger.info(f"Время завершения: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"Лог-файл: {log_file}")
        
        if results["db_file"]:
            logger.info(f"БД сохранена: {results['db_file']}")
        
        results["status"] = "success"
        
    except Exception as e:
        logger.error(f"\n❌ ОШИБКА ПРИ АНАЛИЗЕ: {e}")
        logger.exception("Детали ошибки:")
        results["status"] = "error"
        results["error"] = str(e)
        raise
    
    finally:
        # Закрыть соединение с БД
        if 'db' in locals():
            db.close()
    
    return results


def main():
    """Главная функция для запуска из командной строки."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Полный анализ телеком-данных: Excel → DuckDB → SQL → Reports"
    )
    parser.add_argument(
        "input_file",
        type=str,
        help="Путь к входному Excel файлу"
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default="output/v2",
        help="Директория для выходных файлов (default: output/v2)"
    )
    parser.add_argument(
        "--db",
        type=str,
        default=None,
        help="Путь к файлу БД (default: временная БД в памяти)"
    )
    parser.add_argument(
        "--keep-db",
        action="store_true",
        help="Сохранить БД после анализа"
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Не использовать Parquet кеш"
    )
    
    args = parser.parse_args()
    
    # Запустить анализ
    results = run_full_analysis(
        input_xlsx=args.input_file,
        output_dir=args.output,
        db_path=args.db,
        use_cache=not args.no_cache,
        keep_db=args.keep_db,
    )
    
    # Вывести краткие результаты
    print("\n" + "=" * 80)
    print("РЕЗУЛЬТАТЫ АНАЛИЗА")
    print("=" * 80)
    print(f"Статус: {results['status']}")
    print(f"Строк обработано: {results.get('row_count', 0):,}")
    print(f"Фантомных каналов: {results.get('phantom_count', 0):,} (убыток {results.get('phantom_loss', 0):,.2f} руб)")
    print(f"Убыточных контрактов: {results.get('loss_contracts_count', 0):,} (убыток {results.get('loss_contracts_total', 0):,.2f} руб)")
    print(f"Лог-файл: {results['log_file']}")
    if results.get('excel_report'):
        print(f"Excel отчёт: {results['excel_report']}")
    print("=" * 80)


if __name__ == "__main__":
    main()
