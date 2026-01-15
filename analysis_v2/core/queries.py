"""Модуль для выполнения аналитических SQL запросов."""
from pathlib import Path
from typing import Optional
import pandas as pd
import polars as pl
from loguru import logger

from analysis_v2.core.database import DuckDBManager


class AnalyticsQueries:
    """Класс для выполнения аналитических SQL запросов."""
    
    def __init__(self, db: DuckDBManager):
        """Инициализация.
        
        Args:
            db: Менеджер DuckDB базы данных
        """
        self.db = db
        self.queries_file = Path("queries/analytics_queries.sql")
        
        # Загрузить и выполнить SQL файл для создания VIEW
        if self.queries_file.exists():
            logger.info(f"Загрузка SQL запросов из {self.queries_file.name}")
            self._load_queries()
        else:
            logger.warning(f"Файл запросов не найден: {self.queries_file}")
    
    def _load_queries(self) -> None:
        """Загрузить SQL запросы из файла и создать VIEW."""
        sql_content = self.queries_file.read_text(encoding='utf-8')
        
        # Разделить на отдельные запросы (по CREATE OR REPLACE VIEW)
        statements = []
        current_statement = []
        
        for line in sql_content.split('\n'):
            # Пропускаем комментарии и пустые строки
            stripped = line.strip()
            if not stripped or stripped.startswith('--'):
                continue
            
            current_statement.append(line)
            
            # Если строка заканчивается на ';', это конец запроса
            if stripped.endswith(';'):
                statement = '\n'.join(current_statement)
                if 'CREATE OR REPLACE VIEW' in statement:
                    statements.append(statement)
                current_statement = []
        
        # Выполнить все запросы
        logger.info(f"Создание {len(statements)} VIEW...")
        for statement in statements:
            try:
                self.db.execute(statement)
            except Exception as e:
                logger.error(f"Ошибка при выполнении запроса: {e}")
                logger.debug(f"Запрос: {statement[:200]}...")
        
        logger.info(f"✅ Создано {len(statements)} VIEW")
    
    # ========================================================================
    # ОБЩАЯ СТАТИСТИКА
    # ========================================================================
    
    def get_basic_stats(self) -> pd.DataFrame:
        """Получить базовую статистику по данным."""
        return self.db.query_to_pandas("SELECT * FROM v_basic_stats")
    
    def get_stats_by_segment(self) -> pd.DataFrame:
        """Получить статистику по сегментам."""
        return self.db.query_to_pandas("SELECT * FROM v_stats_by_segment")
    
    # ========================================================================
    # ФАНТОМНЫЕ КАНАЛЫ
    # ========================================================================
    
    def get_phantom_channels(self) -> pd.DataFrame:
        """Получить список фантомных каналов."""
        return self.db.query_to_pandas("SELECT * FROM v_phantom_channels")
    
    def get_phantom_stats(self) -> pd.DataFrame:
        """Получить статистику по фантомным каналам."""
        return self.db.query_to_pandas("SELECT * FROM v_phantom_stats")
    
    def get_phantom_by_region(self) -> pd.DataFrame:
        """Получить фантомные каналы по регионам."""
        return self.db.query_to_pandas("SELECT * FROM v_phantom_by_region")
    
    # ========================================================================
    # АНОМАЛЬНЫЕ КОНТРАКТЫ
    # ========================================================================
    
    def get_loss_contracts(self) -> pd.DataFrame:
        """Получить убыточные контракты."""
        return self.db.query_to_pandas("SELECT * FROM v_loss_contracts")
    
    def get_critical_margin_contracts(self) -> pd.DataFrame:
        """Получить контракты с критически низкой маржой."""
        return self.db.query_to_pandas("SELECT * FROM v_critical_margin_contracts")
    
    def get_zero_revenue_contracts(self) -> pd.DataFrame:
        """Получить контракты с нулевой выручкой."""
        return self.db.query_to_pandas("SELECT * FROM v_zero_revenue_contracts")
    
    # ========================================================================
    # МЕЖРЕГИОНАЛЬНЫЕ КОНТРАКТЫ
    # ========================================================================
    
    def get_interregional_contracts(self) -> pd.DataFrame:
        """Получить межрегиональные контракты."""
        return self.db.query_to_pandas("SELECT * FROM v_interregional_contracts")
    
    def get_interregional_loss(self) -> pd.DataFrame:
        """Получить убыточные межрегиональные контракты."""
        return self.db.query_to_pandas("SELECT * FROM v_interregional_loss")
    
    # ========================================================================
    # АНОМАЛЬНЫЕ КАНАЛЫ
    # ========================================================================
    
    def get_negative_margin_channels(self) -> pd.DataFrame:
        """Получить каналы с отрицательной маржой."""
        return self.db.query_to_pandas("SELECT * FROM v_negative_margin_channels")
    
    def get_top_loss_channels(self, limit: int = 50) -> pd.DataFrame:
        """Получить топ каналов по убыткам."""
        return self.db.query_to_pandas(f"SELECT * FROM v_top_loss_channels LIMIT {limit}")
    
    # ========================================================================
    # КАЧЕСТВО ДАННЫХ
    # ========================================================================
    
    def get_duplicates(self) -> pd.DataFrame:
        """Получить дубликаты."""
        return self.db.query_to_pandas("SELECT * FROM v_duplicates")
    
    def get_missing_values(self) -> pd.DataFrame:
        """Получить пропущенные значения."""
        return self.db.query_to_pandas("SELECT * FROM v_missing_values")
    
    # ========================================================================
    # ВРЕМЕННЫЕ ТРЕНДЫ
    # ========================================================================
    
    def get_monthly_trends(self) -> pd.DataFrame:
        """Получить динамику по месяцам."""
        return self.db.query_to_pandas("SELECT * FROM v_monthly_trends")
    
    # ========================================================================
    # КАСТОМНЫЕ ЗАПРОСЫ
    # ========================================================================
    
    def execute_custom_query(self, query: str) -> pd.DataFrame:
        """Выполнить кастомный SQL запрос.
        
        Args:
            query: SQL запрос
            
        Returns:
            Pandas DataFrame с результатами
        """
        return self.db.query_to_pandas(query)
