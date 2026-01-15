"""Модуль работы с DuckDB базой данных."""
from pathlib import Path
from typing import Optional, Any
import duckdb
import polars as pl
import pandas as pd
from loguru import logger

from analysis_v2.config import business_rules as br


class DuckDBManager:
    """Менеджер для работы с DuckDB базой данных."""
    
    def __init__(self, db_path: Path | str = ":memory:"):
        """Инициализация подключения к DuckDB.
        
        Args:
            db_path: Путь к файлу БД или ":memory:" для in-memory БД
        """
        self.db_path = Path(db_path) if db_path != ":memory:" else db_path
        self.conn: Optional[duckdb.DuckDBPyConnection] = None
        logger.info(f"Инициализация DuckDB: {self.db_path}")
    
    def __enter__(self):
        """Контекстный менеджер: открытие соединения."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Контекстный менеджер: закрытие соединения."""
        self.close()
    
    def connect(self) -> None:
        """Открыть соединение с БД."""
        if self.conn is None:
            logger.debug("Открытие соединения с DuckDB...")
            self.conn = duckdb.connect(str(self.db_path) if self.db_path != ":memory:" else self.db_path)
            logger.debug("Соединение установлено")
    
    def close(self) -> None:
        """Закрыть соединение с БД."""
        if self.conn is not None:
            logger.debug("Закрытие соединения с DuckDB...")
            self.conn.close()
            self.conn = None
            logger.debug("Соединение закрыто")
    
    def execute(self, query: str, params: Optional[tuple] = None) -> duckdb.DuckDBPyConnection:
        """Выполнить SQL запрос.
        
        Args:
            query: SQL запрос
            params: Параметры для запроса
            
        Returns:
            Результат выполнения запроса
        """
        if self.conn is None:
            raise RuntimeError("Соединение с БД не установлено. Используйте connect() или контекстный менеджер.")
        
        logger.debug(f"Выполнение SQL: {query[:100]}...")
        if params:
            return self.conn.execute(query, params)
        return self.conn.execute(query)
    
    def load_dataframe(
        self,
        df: pl.DataFrame | pd.DataFrame,
        table_name: str,
        *,
        if_exists: str = "replace",
    ) -> None:
        """Загрузить DataFrame в таблицу DuckDB.
        
        Args:
            df: DataFrame (Polars или Pandas)
            table_name: Название таблицы
            if_exists: Что делать если таблица существует ('replace', 'append', 'fail')
        """
        if self.conn is None:
            raise RuntimeError("Соединение с БД не установлено")
        
        logger.info(f"Загрузка данных в таблицу '{table_name}': {len(df):,} строк")
        
        # Конвертация Polars → Pandas для DuckDB
        if isinstance(df, pl.DataFrame):
            logger.debug("Конвертация Polars → Pandas...")
            df = df.to_pandas()
        
        # Загрузка в DuckDB
        if if_exists == "replace":
            logger.debug(f"Удаление таблицы '{table_name}' если существует...")
            self.conn.execute(f"DROP TABLE IF EXISTS {table_name}")
        
        logger.debug(f"Создание таблицы '{table_name}'...")
        self.conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM df")
        
        # Проверка
        count = self.conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        logger.info(f"Загружено в '{table_name}': {count:,} строк")
    
    def load_parquet(
        self,
        parquet_path: Path | str,
        table_name: str,
        *,
        if_exists: str = "replace",
    ) -> None:
        """Загрузить Parquet файл напрямую в таблицу DuckDB.
        
        DuckDB может читать Parquet напрямую, без промежуточной загрузки в память!
        
        Args:
            parquet_path: Путь к Parquet файлу
            table_name: Название таблицы
            if_exists: Что делать если таблица существует
        """
        if self.conn is None:
            raise RuntimeError("Соединение с БД не установлено")
        
        parquet_path = Path(parquet_path)
        if not parquet_path.exists():
            raise FileNotFoundError(f"Файл не найден: {parquet_path}")
        
        logger.info(f"Загрузка Parquet в таблицу '{table_name}': {parquet_path.name}")
        
        if if_exists == "replace":
            logger.debug(f"Удаление таблицы '{table_name}' если существует...")
            self.conn.execute(f"DROP TABLE IF EXISTS {table_name}")
        
        logger.debug(f"Создание таблицы '{table_name}' из Parquet...")
        self.conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM read_parquet('{parquet_path}')")
        
        # Проверка
        count = self.conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        logger.info(f"Загружено в '{table_name}': {count:,} строк")
    
    def query_to_polars(self, query: str) -> pl.DataFrame:
        """Выполнить SQL запрос и вернуть результат как Polars DataFrame.
        
        Args:
            query: SQL запрос
            
        Returns:
            Polars DataFrame с результатами
        """
        if self.conn is None:
            raise RuntimeError("Соединение с БД не установлено")
        
        logger.debug(f"Выполнение запроса → Polars: {query[:100]}...")
        result = self.conn.execute(query).fetchdf()  # Получаем Pandas DataFrame
        df = pl.from_pandas(result)
        logger.debug(f"Результат: {len(df):,} строк × {len(df.columns)} колонок")
        return df
    
    def query_to_pandas(self, query: str) -> pd.DataFrame:
        """Выполнить SQL запрос и вернуть результат как Pandas DataFrame.
        
        Args:
            query: SQL запрос
            
        Returns:
            Pandas DataFrame с результатами
        """
        if self.conn is None:
            raise RuntimeError("Соединение с БД не установлено")
        
        logger.debug(f"Выполнение запроса → Pandas: {query[:100]}...")
        df = self.conn.execute(query).fetchdf()
        logger.debug(f"Результат: {len(df):,} строк × {len(df.columns)} колонок")
        return df
    
    def get_table_info(self, table_name: str) -> dict[str, Any]:
        """Получить информацию о таблице.
        
        Args:
            table_name: Название таблицы
            
        Returns:
            Словарь с информацией о таблице
        """
        if self.conn is None:
            raise RuntimeError("Соединение с БД не установлено")
        
        # Количество строк
        count = self.conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        
        # Схема таблицы
        schema = self.conn.execute(f"DESCRIBE {table_name}").fetchdf()
        
        return {
            "table_name": table_name,
            "row_count": count,
            "column_count": len(schema),
            "schema": schema,
        }
    
    def list_tables(self) -> list[str]:
        """Получить список всех таблиц в БД.
        
        Returns:
            Список названий таблиц
        """
        if self.conn is None:
            raise RuntimeError("Соединение с БД не установлено")
        
        result = self.conn.execute("SHOW TABLES").fetchall()
        return [row[0] for row in result]


def create_database(
    data_file: Path | str,
    db_path: Path | str = "data/analysis.duckdb",
    *,
    use_parquet_cache: bool = True,
) -> DuckDBManager:
    """Создать DuckDB базу данных из Excel файла.
    
    Args:
        data_file: Путь к Excel файлу
        db_path: Путь к файлу БД DuckDB
        use_parquet_cache: Использовать Parquet кеш для быстрой загрузки
        
    Returns:
        Менеджер БД с загруженными данными
    """
    from analysis_v2.core.io import load_data
    
    data_file = Path(data_file)
    db_path = Path(db_path)
    
    # Создать директорию для БД
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    logger.info("=" * 80)
    logger.info("СОЗДАНИЕ DUCKDB БАЗЫ ДАННЫХ")
    logger.info("=" * 80)
    
    # Создать менеджер БД
    db = DuckDBManager(db_path)
    db.connect()
    
    # Загрузить данные
    logger.info(f"Загрузка из Excel: {data_file.name}")
    df = load_data(data_file, use_cache=use_parquet_cache, preprocess=True)
    db.load_dataframe(df, "raw_data")
    
    # Информация о таблице
    info = db.get_table_info("raw_data")
    logger.info(f"\n📊 Таблица 'raw_data':")
    logger.info(f"  Строк: {info['row_count']:,}")
    logger.info(f"  Колонок: {info['column_count']}")
    
    logger.info("=" * 80)
    logger.info("✅ База данных создана успешно!")
    logger.info(f"📁 Файл БД: {db_path}")
    logger.info("=" * 80)
    
    return db
