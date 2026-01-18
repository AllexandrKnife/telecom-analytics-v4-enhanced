"""Бизнес-правила и константы проекта."""
from typing import Final

# ============================================================================
# КОЛОНКИ ДАННЫХ
# ============================================================================

# Временные колонки
COL_DATE: Final[str] = "date_calendar"

# Идентификаторы
COL_CONTRACT: Final[str] = "Контракт"
COL_CHANNEL: Final[str] = "Канал"
COL_CLIENT_NAME: Final[str] = "Наименование клиента"
COL_SERVICE_ID: Final[str] = "ID Сервиса"

# Финансовые колонки (исходные из Excel)
COL_REVENUE_SERVICE: Final[str] = "Выручка по сервису"
COL_REVENUE_CONTRACT: Final[str] = "Выручка по контракту"
COL_COST_CONTRACT: Final[str] = "Затраты по контракту"
COL_MARGIN_RESOURCE_PCT: Final[str] = "Маржинальность по ресурсу %"
COL_MARGIN_RESOURCE_RUB: Final[str] = "Маржинальность по ресурсу руб"
COL_MARGIN_CONTRACT_PCT: Final[str] = "Маржинальность по контракту %"
COL_MARGIN_CONTRACT_RUB: Final[str] = "Маржинальность по контракту руб"

# Финансовые колонки (стандартизированные для анализа)
# КРИТИЧНО: Для каналов используем "Выручка по сервису", для контрактов - "Выручка по контракту"
COL_REVENUE: Final[str] = "Выручка"  # = Выручка по сервису (channel-level)
COL_COST: Final[str] = "Затраты"    # = Затраты по контракту
COL_MARGIN_RUB: Final[str] = "Маржа"  # = Маржинальность по ресурсу руб (channel-level)
COL_MARGIN_PCT: Final[str] = "Маржа %"  # = Маржинальность по ресурсу % (channel-level, конвертированная)

# География
COL_REGION_COST: Final[str] = "Регион затрат"
COL_BRANCH_COST: Final[str] = "Филиал затрат"
COL_REGION_REVENUE: Final[str] = "Регион выручки"
COL_BRANCH_REVENUE: Final[str] = "Филиал выручки"

# Классификация
COL_SEGMENT: Final[str] = "Сегмент"
COL_SERVICE_TYPE: Final[str] = "Тип Сервиса"
COL_RESOURCE_TYPE: Final[str] = "Тип ресурса"

# Менеджеры
COL_SALES_MANAGER_NAME: Final[str] = "ФИО Sales Manage"
COL_SALES_MANAGER_ID: Final[str] = "Таб. № Sales Manage"

# ============================================================================
# КЛЮЧИ ДЛЯ ГРУППИРОВКИ И ДЕДУПЛИКАЦИИ
# ============================================================================

# Ключ для поиска дубликатов (строгий)
KEY_COLS_DUPLICATES: Final[tuple[str, ...]] = (
    COL_CONTRACT,
    COL_CHANNEL,
    COL_DATE,
    COL_CLIENT_NAME,
)

# Ключ для группировки по контракту
KEY_COLS_CONTRACT: Final[tuple[str, ...]] = (
    COL_CONTRACT,
    COL_DATE,
)

# Ключ для группировки по каналу
KEY_COLS_CHANNEL: Final[tuple[str, ...]] = (
    COL_CONTRACT,
    COL_CHANNEL,
    COL_DATE,
)

# Географические колонки
KEY_COLS_GEO: Final[tuple[str, ...]] = (
    COL_REGION_COST,
    COL_BRANCH_COST,
    COL_REGION_REVENUE,
    COL_BRANCH_REVENUE,
)

# Финансовые колонки (для агрегации)
FINANCIAL_COLS: Final[tuple[str, ...]] = (
    COL_REVENUE,
    COL_COST,
    COL_MARGIN_RUB,
    COL_MARGIN_PCT,
)

# Целевые колонки отчётов (для строгого порядка)
REPORT_COLUMNS_QA: Final[tuple[str, ...]] = (
    "СВОДКА: Всего метрик: 29 | ✅ OK: 8 | ⚠️ Требуют внимания: 21",
)

REPORT_COLUMNS_CONTRACTS: Final[tuple[str, ...]] = (
    "Регион затрат",
    "Филиал затрат",
    "Регион выручки",
    "Филиал выручки",
    "Наименование клиента",
    "Контракт",
    "Сегмент",
    "Менеджер ФИО",
    "Стратегический",
    "Приоритет",  # Уровень приоритета с символами (■/●/▲)
    "Проблема и действие",  # НОВОЕ: Объединённая колонка для конечных пользователей
    "Выручка (год), руб",
    "Затраты (год), руб",
    "Маржа контракта (руб)",
    "Маржа контракта (%)",
    "Суммарный потенциал экономии по аренде (руб/год)",
    "Количество каналов",
    "Убыточных каналов",
    "Доходных каналов",
    "Кол-во каналов с аномалией аренды",
    "Кол-во каналов с другими аномалиями",
)

REPORT_COLUMNS_CHANNELS: Final[tuple[str, ...]] = (
    # География (4 колонки)
    "Регион затрат",
    "Филиал затрат",
    "Регион выручки",
    "Филиал выручки",
    # Идентификация (5 колонок)
    "Наименование клиента",
    "Контракт",
    "Сегмент",
    "Менеджер ФИО",
    "Канал",
    # Характеристики (3 колонки)
    "Тип Сервиса",
    "Тип ресурса",
    "Поставщик (наименование НФС)",
    # Флаги (2 колонки)
    "Стратегический канал",
    "Канал аномального контракта",  # НОВОЕ: флаг 0/1
    # ML-анализ (2 колонки) — КЛЮЧЕВЫЕ ДЛЯ ПОЛЬЗОВАТЕЛЕЙ
    "Приоритет",  # НОВОЕ: ■ Критический / ● Высокий / ▲ Средний
    "Проблема и действие",  # НОВОЕ: объединённое объяснение
    # Финансовые показатели (6 колонок)
    "Стоимость аренды 1C",
    "Затраты по каналу (год), руб",
    "Маржа канала (руб)",
    "Маржа канала (%)",
    "Убыток канала (руб)",
    "Выручка контракта (год), руб",
    # Потенциал экономии (2 колонки)
    "Потенциал экономии, руб/мес",
    "Потенциал экономии, руб/год",
    # Статистика группы (3 колонки)
    "Медиана группы, руб/мес",
    "Отклонение к медиане, раз",
    "Верхний порог (IQR), руб/мес",
    # Дополнительная информация (2 колонки)
    "Доля канала в выручке контракта, %",
    "Месяцев в данных",
)

REPORT_COLUMNS_PHANTOM: Final[tuple[str, ...]] = (
    "Регион затрат",
    "Филиал затрат",
    "Регион выручки",
    "Филиал выручки",
    "Наименование клиента",
    "Контракт",
    "Сегмент",
    "Менеджер ФИО",
    "Стратегический канал",
    "Канал",
    "Тип Сервиса",
    "Тип ресурса",
    "Поставщик (наименование НФС)",
    "Убыток канала (руб)",
    "Выручка по каналу (год), руб",
    "Затраты по каналу (год), руб",
    "Маржа канала (руб)",
    "Маржа канала (%)",
    "Стоимость аренды 1C",
    "Выручка контракта (год), руб",
    "Доля канала в выручке контракта, %",
    "Флаг_фантомный",
    "Флаг_аномалия_аренды",
    "Флаг_аномалия_канала",
)

REPORT_COLUMNS_INTERREG_CONTRACTS: Final[tuple[str, ...]] = (
    "Регион затрат",
    "Филиал затрат",
    "Регион выручки",
    "Филиал выручки",
    "Наименование клиента",
    "Контракт",
    "Сегмент",
    "Менеджер ФИО",
    "Суммарный убыток по каналам, руб",
    "Кол-во межрегиональных (регион)",
    "Кол-во межфилиальных",
    "Маржа контракта (руб)",
    "Выручка (год), руб",
    "Затраты (год), руб",
    "Маржа контракта (%)",
    "Стратегический",
)

REPORT_COLUMNS_INTERREG_CHANNELS: Final[tuple[str, ...]] = (
    "Регион затрат",
    "Филиал затрат",
    "Регион выручки",
    "Филиал выручки",
    "Наименование клиента",
    "Контракт",
    "Сегмент",
    "Менеджер ФИО",
    "Стратегический",  # ИСПРАВЛЕНО: добавлена колонка
    "Канал",
    "Убыток канала (руб)",
    "Выручка по каналу (год), руб",
    "Затраты по каналу (год), руб",
    "Маржа канала (руб)",
    "Маржа канала (%)",
    "Флаг_межрегиональный",
    "Флаг_межфилиальный",
)

# ============================================================================
# ПОРОГИ И ПРАВИЛА ВАЛИДАЦИИ
# ============================================================================

# Выручка (Revenue)
REVENUE_MIN_VALID: Final[float] = -1_000_000.0  # Допустимая отрицательная выручка (корректировки)
REVENUE_WARNING_NEGATIVE: Final[bool] = True  # Логировать отрицательную выручку как WARNING

# Затраты (Cost)
COST_MIN_VALID: Final[float] = 0.0  # Отрицательные затраты НЕДОПУСТИМЫ
COST_REPLACE_NEGATIVE_WITH: Final[float] = 0.0  # Заменять отрицательные на 0

# Маржа (Margin)
MARGIN_FORMAT_PERCENT: Final[bool] = True  # Хранить в процентах (10.0 = 10%)
MARGIN_TOLERANCE_RUB: Final[float] = 0.01  # Допуск при проверке: margin_руб == revenue - cost

# Фантомные каналы (LTM-based detection)
# КРИТИЧНО: Используем LTM (Last Twelve Months) вместо месячных данных
PHANTOM_REVENUE_LTM_THRESHOLD: Final[float] = 0.01  # Tolerance для сравнения с нулём (1 копейка)
PHANTOM_MIN_COST_LTM_THRESHOLD: Final[float] = 1000.0  # Минимум 1000 руб. за 12 мес (фильтр шума)
PHANTOM_LTM_MONTHS: Final[int] = 12  # LTM window для расчёта
# DEPRECATED: Старые константы (оставлены для обратной совместимости с Python валидацией)
PHANTOM_REVENUE_THRESHOLD: Final[float] = 0.0  # DEPRECATED: используйте PHANTOM_REVENUE_LTM_THRESHOLD
PHANTOM_COST_THRESHOLD: Final[float] = 0.0     # DEPRECATED: используйте PHANTOM_MIN_COST_LTM_THRESHOLD

# Дубликаты
# РЕШЕНИЕ: Агрегируем (правильнее для LTM анализа), но v3 удаляет - это причина расхождения
DUPLICATES_AGGREGATE: Final[bool] = True  # True = агрегировать (v4), False = удалять (v3)
DUPLICATES_LOG_THRESHOLD: Final[float] = 0.0  # Логировать если revenue дубликатов > 0

# ============================================================================
# НАСТРОЙКИ ЛОГИРОВАНИЯ
# ============================================================================

# Уровни логирования для разных событий
LOG_LEVEL_NEGATIVE_REVENUE: Final[str] = "WARNING"
LOG_LEVEL_NEGATIVE_COST: Final[str] = "ERROR"
LOG_LEVEL_DUPLICATES_WITH_REVENUE: Final[str] = "CRITICAL"
LOG_LEVEL_PHANTOM_CHANNELS: Final[str] = "WARNING"
LOG_LEVEL_MARGIN_MISMATCH: Final[str] = "ERROR"

# ============================================================================
# ПУТИ К ФАЙЛАМ
# ============================================================================

# Входные данные
INPUT_DIR: Final[str] = "input"
INPUT_FILE_PATTERN: Final[str] = "*.xlsx"

# Кеш
CACHE_DIR: Final[str] = "cache/v2_fixed"
CACHE_FORMAT: Final[str] = "parquet"

# Выходные данные
OUTPUT_DIR: Final[str] = "output/v2"
OUTPUT_FILE_PREFIX: Final[str] = "analysis_report"
OUTPUT_FILE_SUFFIX: Final[str] = ".xlsx"

# Логи и аудит
LOGS_DIR: Final[str] = "logs"
AUDIT_FILE_PREFIX: Final[str] = "audit"
AUDIT_FILE_SUFFIX: Final[str] = ".csv"

# ============================================================================
# НАСТРОЙКИ EXCEL ОТЧЁТА
# ============================================================================

# Названия листов
SHEET_QUALITY: Final[str] = "00_Качество_данных"
SHEET_ANOMALOUS_CONTRACTS: Final[str] = "01_Аномальные_контракты"
SHEET_ANOMALOUS_CHANNELS: Final[str] = "02_Аномальные_каналы"
SHEET_PHANTOM_CHANNELS: Final[str] = "03_Фантомные_каналы"
SHEET_INTERREGIONAL_CONTRACTS: Final[str] = "04_Межрег_убыт_контракты"
SHEET_INTERREGIONAL_LOSS: Final[str] = "05_Межрег_убыт_каналы"

# Порядок листов
SHEET_ORDER: Final[tuple[str, ...]] = (
    SHEET_QUALITY,
    SHEET_ANOMALOUS_CONTRACTS,
    SHEET_ANOMALOUS_CHANNELS,
    SHEET_PHANTOM_CHANNELS,
    SHEET_INTERREGIONAL_CONTRACTS,
    SHEET_INTERREGIONAL_LOSS,
)

# ============================================================================
# МАППИНГ КОЛОНОК (Excel → Стандартизированные)
# ============================================================================

COLUMN_MAPPING: Final[dict[str, str]] = {
    COL_REVENUE_SERVICE: COL_REVENUE,  # Для каналов используем выручку по сервису
    COL_COST_CONTRACT: COL_COST,
    COL_MARGIN_RESOURCE_RUB: COL_MARGIN_RUB,  # Для каналов используем маржу по ресурсу
    COL_MARGIN_RESOURCE_PCT: COL_MARGIN_PCT,
}
