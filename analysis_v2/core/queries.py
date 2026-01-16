"""Модуль для выполнения аналитических SQL запросов."""
from pathlib import Path
from typing import Optional
import pandas as pd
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
        self.queries_file = Path(__file__).parent.parent.parent / "sql" / "legacy" / "analytics_queries.sql"
        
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
        in_multiline_comment = False
        
        for line in sql_content.split('\n'):
            stripped = line.strip()
            
            # Обработка многострочных комментариев
            if '/*' in stripped:
                in_multiline_comment = True
            if '*/' in stripped:
                in_multiline_comment = False
                continue
            
            # Пропускаем однострочные комментарии и пустые строки
            if in_multiline_comment or not stripped or stripped.startswith('--'):
                continue
            
            current_statement.append(line)
            
            # Если строка заканчивается на ';', это конец запроса
            if stripped.endswith(';'):
                statement = '\n'.join(current_statement)
                if 'CREATE OR REPLACE VIEW' in statement:
                    statements.append(statement)
                    view_name = statement.split('CREATE OR REPLACE VIEW')[1].split('AS')[0].strip()
                    logger.debug(f"Найдена VIEW: {view_name}")
                current_statement = []
        
        # Выполнить все запросы
        logger.info(f"Создание {len(statements)} VIEW...")
        created_count = 0
        for i, statement in enumerate(statements, 1):
            try:
                view_name = statement.split('CREATE OR REPLACE VIEW')[1].split('AS')[0].strip()
                logger.info(f"  [{i}/{len(statements)}] Создание VIEW: {view_name}")
                self.db.execute(statement)
                created_count += 1
                logger.debug(f"    ✅ VIEW создана успешно")
            except Exception as e:
                logger.error(f"    ❌ Ошибка при создании VIEW {i}: {e}")
                logger.debug(f"    Запрос: {statement[:300]}...")
        
        logger.info(f"✅ Успешно создано {created_count}/{len(statements)} VIEW")

    def _fetch_view(self, view_name: str, *, limit: Optional[int] = None) -> pd.DataFrame:
        """Вспомогательный метод для чтения VIEW.

        Args:
            view_name: имя VIEW
            limit: опциональное ограничение количества строк
        """
        query = f"SELECT * FROM {view_name}"
        if limit is not None:
            query += f" LIMIT {int(limit)}"
        return self.db.query_to_pandas(query)
    
    # ========================================================================
    # ОБЩАЯ СТАТИСТИКА
    # ========================================================================
    
    def get_basic_stats(self) -> pd.DataFrame:
        """Получить базовую статистику по данным."""
        return self._fetch_view("v_basic_stats")
    
    def get_stats_by_segment(self) -> pd.DataFrame:
        """Получить статистику по сегментам."""
        return self._fetch_view("v_stats_by_segment")
    
    # ========================================================================
    # ФАНТОМНЫЕ КАНАЛЫ
    # ========================================================================
    
    def get_phantom_channels(self) -> pd.DataFrame:
        """Получить список фантомных каналов."""
        return self._fetch_view("v_phantom_channels")
    
    def get_phantom_stats(self) -> pd.DataFrame:
        """Получить статистику по фантомным каналам."""
        return self._fetch_view("v_phantom_stats")
    
    def get_phantom_by_region(self) -> pd.DataFrame:
        """Получить фантомные каналы по регионам."""
        return self._fetch_view("v_phantom_by_region")
    
    # ========================================================================
    # АНОМАЛЬНЫЕ КОНТРАКТЫ
    # ========================================================================
    
    def get_loss_contracts(self) -> pd.DataFrame:
        """Получить убыточные контракты."""
        return self._fetch_view("v_loss_contracts")
    
    def get_critical_margin_contracts(self) -> pd.DataFrame:
        """Получить контракты с критически низкой маржой."""
        return self._fetch_view("v_critical_margin_contracts")
    
    def get_zero_revenue_contracts(self) -> pd.DataFrame:
        """Получить контракты с нулевой выручкой."""
        return self._fetch_view("v_zero_revenue_contracts")

    def get_contracts_summary(self) -> pd.DataFrame:
        """Получить агрегированный свод по контрактам."""
        return self._fetch_view("v_contracts_summary")

    def get_anomalous_contracts(self, *, use_ml: bool = True) -> pd.DataFrame:
        """Получить список аномальных контрактов.
        
        Args:
            use_ml: Использовать ML-детекцию (если доступна таблица contracts_with_anomalies)
        """
        if use_ml:
            # Попытаться использовать ML-результаты
            try:
                ml_results = self.db.query_to_pandas("SELECT * FROM contracts_with_anomalies WHERE is_contract_anomaly = 1")
                if not ml_results.empty:
                    logger.debug(f"Используем ML-детекцию: {len(ml_results)} аномальных контрактов")
                    return ml_results
            except Exception as e:
                logger.debug(f"ML-таблица недоступна, используем VIEW: {e}")
        
        return self._fetch_view("v_anomalous_contracts")
    
    # ========================================================================
    # МЕЖРЕГИОНАЛЬНЫЕ КОНТРАКТЫ
    # ========================================================================
    
    def get_interregional_contracts(self) -> pd.DataFrame:
        """Получить межрегиональные контракты."""
        return self._fetch_view("v_interregional_contracts")
    
    def get_interregional_loss(self) -> pd.DataFrame:
        """Получить убыточные межрегиональные контракты."""
        return self._fetch_view("v_interregional_loss")
    
    # ========================================================================
    # АНОМАЛЬНЫЕ КАНАЛЫ
    # ========================================================================
    
    def get_negative_margin_channels(self) -> pd.DataFrame:
        """Получить каналы с отрицательной маржой."""
        return self._fetch_view("v_negative_margin_channels")
    
    def get_top_loss_channels(self, limit: int = 50) -> pd.DataFrame:
        """Получить топ каналов по убыткам."""
        return self._fetch_view("v_top_loss_channels", limit=limit)

    def get_contract_channels_detail(self) -> pd.DataFrame:
        """Получить детализацию каналов внутри контрактов."""
        return self._fetch_view("v_contract_channels_detail")

    def get_channels_enriched(self) -> pd.DataFrame:
        """Получить обогащённые данные по каналам для детекции аномалий."""
        return self._fetch_view("v_channels_enriched")
    
    def get_anomalous_channels(self) -> pd.DataFrame:
        """Получить список аномальных каналов."""
        return self._fetch_view("v_anomalous_channels")
    
    # ========================================================================
    # КАЧЕСТВО ДАННЫХ
    # ========================================================================
    
    def get_duplicates(self) -> pd.DataFrame:
        """Получить дубликаты."""
        return self._fetch_view("v_duplicates")
    
    def get_missing_values(self) -> pd.DataFrame:
        """Получить пропущенные значения."""
        return self._fetch_view("v_missing_values")

    def get_quality_metrics(self) -> pd.DataFrame:
        """Получить агрегированные метрики качества данных."""
        return self._fetch_view("v_quality_metrics")
    
    # ========================================================================
    # ВРЕМЕННЫЕ ТРЕНДЫ
    # ========================================================================
    
    def get_monthly_trends(self) -> pd.DataFrame:
        """Получить динамику по месяцам."""
        return self._fetch_view("v_monthly_trends")
    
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
