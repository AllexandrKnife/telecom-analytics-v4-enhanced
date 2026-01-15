"""Модуль генерации Excel отчётов из SQL результатов."""
from pathlib import Path
from datetime import datetime
from typing import Optional
import pandas as pd
from loguru import logger

try:
    import xlsxwriter
except ImportError:
    logger.error("xlsxwriter не установлен. Установите: pip install xlsxwriter")
    raise

from analysis_v2.core.queries import AnalyticsQueries
from analysis_v2.config import business_rules as br


def generate_excel_report(
    queries: AnalyticsQueries,
    output_dir: Path | str,
    timestamp: Optional[str] = None,
) -> Path:
    """Сгенерировать Excel отчёт из SQL результатов.
    
    Args:
        queries: Объект AnalyticsQueries с подключением к БД
        output_dir: Директория для сохранения отчёта
        timestamp: Временная метка для имени файла (если None, создаётся автоматически)
        
    Returns:
        Путь к созданному Excel файлу
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if timestamp is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    output_file = output_dir / f"telecom_analysis_{timestamp}.xlsx"
    
    logger.info("=" * 80)
    logger.info("ГЕНЕРАЦИЯ EXCEL ОТЧЁТА")
    logger.info("=" * 80)
    logger.info(f"Выходной файл: {output_file}")
    
    # Создать Excel writer
    writer = pd.ExcelWriter(output_file, engine='xlsxwriter')
    workbook = writer.book
    
    # Форматы
    header_format = workbook.add_format({
        'bold': True,
        'bg_color': '#4472C4',
        'font_color': 'white',
        'border': 1,
        'align': 'center',
        'valign': 'vcenter',
    })
    
    currency_format = workbook.add_format({
        'num_format': '#,##0.00 ₽',
        'border': 1,
    })
    
    percent_format = workbook.add_format({
        'num_format': '0.00%',
        'border': 1,
    })
    
    number_format = workbook.add_format({
        'num_format': '#,##0',
        'border': 1,
    })
    
    text_format = workbook.add_format({
        'border': 1,
        'align': 'left',
    })
    
    date_format = workbook.add_format({
        'num_format': 'yyyy-mm-dd',
        'border': 1,
    })
    
    # ========================================================================
    # ЛИСТ 00: ОБЩАЯ СТАТИСТИКА
    # ========================================================================
    logger.info("Создание листа: 00_Общая_статистика")
    
    stats = queries.get_basic_stats()
    stats_by_segment = queries.get_stats_by_segment()
    
    # Создать лист
    worksheet = workbook.add_worksheet("00_Общая_статистика")
    
    # Заголовок
    worksheet.write(0, 0, "ОБЩАЯ СТАТИСТИКА", header_format)
    worksheet.merge_range(0, 0, 0, 3, "ОБЩАЯ СТАТИСТИКА", header_format)
    
    # Базовая статистика
    row = 2
    worksheet.write(row, 0, "Показатель", header_format)
    worksheet.write(row, 1, "Значение", header_format)
    
    row += 1
    worksheet.write(row, 0, "Всего строк", text_format)
    worksheet.write(row, 1, int(stats['total_rows'][0]), number_format)
    
    row += 1
    worksheet.write(row, 0, "Уникальных контрактов", text_format)
    worksheet.write(row, 1, int(stats['unique_contracts'][0]), number_format)
    
    row += 1
    worksheet.write(row, 0, "Уникальных каналов", text_format)
    worksheet.write(row, 1, int(stats['unique_channels'][0]), number_format)
    
    row += 1
    worksheet.write(row, 0, "Уникальных клиентов", text_format)
    worksheet.write(row, 1, int(stats['unique_clients'][0]), number_format)
    
    row += 2
    worksheet.write(row, 0, "Общая выручка", text_format)
    worksheet.write(row, 1, float(stats['total_revenue'][0]), currency_format)
    
    row += 1
    worksheet.write(row, 0, "Общие затраты", text_format)
    worksheet.write(row, 1, float(stats['total_cost'][0]), currency_format)
    
    row += 1
    worksheet.write(row, 0, "Общая маржа", text_format)
    worksheet.write(row, 1, float(stats['total_margin'][0]), currency_format)
    
    row += 1
    worksheet.write(row, 0, "Средняя маржа %", text_format)
    worksheet.write(row, 1, float(stats['avg_margin_pct'][0]) / 100, percent_format)
    
    # Статистика по сегментам
    row += 3
    worksheet.write(row, 0, "СТАТИСТИКА ПО СЕГМЕНТАМ", header_format)
    worksheet.merge_range(row, 0, row, 5, "СТАТИСТИКА ПО СЕГМЕНТАМ", header_format)
    
    row += 1
    stats_by_segment.to_excel(writer, sheet_name="00_Общая_статистика", startrow=row, index=False)
    
    # Форматирование
    worksheet.set_column('A:A', 30)
    worksheet.set_column('B:B', 20)
    
    # ========================================================================
    # ЛИСТ 01: ФАНТОМНЫЕ КАНАЛЫ
    # ========================================================================
    logger.info("Создание листа: 01_Фантомные_каналы")
    
    phantom_channels = queries.get_phantom_channels()
    
    if len(phantom_channels) > 0:
        phantom_channels.to_excel(writer, sheet_name="01_Фантомные_каналы", index=False)
        worksheet = writer.sheets["01_Фантомные_каналы"]
        
        # Форматирование заголовков
        for col_num, value in enumerate(phantom_channels.columns.values):
            worksheet.write(0, col_num, value, header_format)
        
        # Автофильтр
        worksheet.autofilter(0, 0, len(phantom_channels), len(phantom_channels.columns) - 1)
        worksheet.freeze_panes(1, 0)
        
        # Ширина колонок
        worksheet.set_column('A:A', 12)  # date
        worksheet.set_column('B:B', 15)  # contract
        worksheet.set_column('C:C', 20)  # channel
        worksheet.set_column('D:D', 40)  # client
        worksheet.set_column('E:E', 15)  # segment
        worksheet.set_column('F:F', 20)  # service_type
        worksheet.set_column('G:G', 20)  # cost_region
        worksheet.set_column('H:H', 20)  # cost_branch
        worksheet.set_column('I:I', 15)  # cost
        worksheet.set_column('J:J', 15)  # margin
    
    # ========================================================================
    # ЛИСТ 02: УБЫТОЧНЫЕ КОНТРАКТЫ
    # ========================================================================
    logger.info("Создание листа: 02_Убыточные_контракты")
    
    loss_contracts = queries.get_loss_contracts()
    
    if len(loss_contracts) > 0:
        loss_contracts.to_excel(writer, sheet_name="02_Убыточные_контракты", index=False)
        worksheet = writer.sheets["02_Убыточные_контракты"]
        
        # Форматирование заголовков
        for col_num, value in enumerate(loss_contracts.columns.values):
            worksheet.write(0, col_num, value, header_format)
        
        # Автофильтр
        worksheet.autofilter(0, 0, len(loss_contracts), len(loss_contracts.columns) - 1)
        worksheet.freeze_panes(1, 0)
        
        # Ширина колонок
        worksheet.set_column('A:A', 15)  # contract
        worksheet.set_column('B:B', 40)  # client
        worksheet.set_column('C:C', 15)  # segment
        worksheet.set_column('D:D', 12)  # channel_count
        worksheet.set_column('E:E', 15)  # total_revenue
        worksheet.set_column('F:F', 15)  # total_cost
        worksheet.set_column('G:G', 15)  # total_margin
        worksheet.set_column('H:H', 12)  # avg_margin_pct
    
    # ========================================================================
    # ЛИСТ 03: МЕЖРЕГИОНАЛЬНЫЕ УБЫТОЧНЫЕ
    # ========================================================================
    logger.info("Создание листа: 03_Межрегиональные_убыточные")
    
    interregional_loss = queries.get_interregional_loss()
    
    if len(interregional_loss) > 0:
        interregional_loss.to_excel(writer, sheet_name="03_Межрегиональные", index=False)
        worksheet = writer.sheets["03_Межрегиональные"]
        
        # Форматирование заголовков
        for col_num, value in enumerate(interregional_loss.columns.values):
            worksheet.write(0, col_num, value, header_format)
        
        # Автофильтр
        worksheet.autofilter(0, 0, len(interregional_loss), len(interregional_loss.columns) - 1)
        worksheet.freeze_panes(1, 0)
        
        # Ширина колонок
        worksheet.set_column('A:A', 15)  # contract
        worksheet.set_column('B:B', 40)  # client
        worksheet.set_column('C:C', 20)  # cost_region
        worksheet.set_column('D:D', 20)  # cost_branch
        worksheet.set_column('E:E', 20)  # revenue_region
        worksheet.set_column('F:F', 20)  # revenue_branch
        worksheet.set_column('G:G', 15)  # total_revenue
        worksheet.set_column('H:H', 15)  # total_cost
        worksheet.set_column('I:I', 15)  # total_margin
    
    # ========================================================================
    # ЛИСТ 04: ТОП УБЫТОЧНЫХ КАНАЛОВ
    # ========================================================================
    logger.info("Создание листа: 04_Топ_убыточных_каналов")
    
    top_loss_channels = queries.get_top_loss_channels(limit=100)
    
    if len(top_loss_channels) > 0:
        top_loss_channels.to_excel(writer, sheet_name="04_Топ_убытков", index=False)
        worksheet = writer.sheets["04_Топ_убытков"]
        
        # Форматирование заголовков
        for col_num, value in enumerate(top_loss_channels.columns.values):
            worksheet.write(0, col_num, value, header_format)
        
        # Автофильтр
        worksheet.autofilter(0, 0, len(top_loss_channels), len(top_loss_channels.columns) - 1)
        worksheet.freeze_panes(1, 0)
        
        # Ширина колонок
        worksheet.set_column('A:A', 12)  # date
        worksheet.set_column('B:B', 15)  # contract
        worksheet.set_column('C:C', 20)  # channel
        worksheet.set_column('D:D', 40)  # client
        worksheet.set_column('E:E', 20)  # service_type
        worksheet.set_column('F:F', 15)  # revenue
        worksheet.set_column('G:G', 15)  # cost
        worksheet.set_column('H:H', 15)  # margin
    
    # ========================================================================
    # ЛИСТ 05: ВРЕМЕННЫЕ ТРЕНДЫ
    # ========================================================================
    logger.info("Создание листа: 05_Временные_тренды")
    
    monthly_trends = queries.get_monthly_trends()
    
    if len(monthly_trends) > 0:
        monthly_trends.to_excel(writer, sheet_name="05_Тренды", index=False)
        worksheet = writer.sheets["05_Тренды"]
        
        # Форматирование заголовков
        for col_num, value in enumerate(monthly_trends.columns.values):
            worksheet.write(0, col_num, value, header_format)
        
        # Автофильтр
        worksheet.autofilter(0, 0, len(monthly_trends), len(monthly_trends.columns) - 1)
        worksheet.freeze_panes(1, 0)
        
        # Ширина колонок
        worksheet.set_column('A:A', 12)  # month
        worksheet.set_column('B:B', 12)  # row_count
        worksheet.set_column('C:C', 12)  # contracts
        worksheet.set_column('D:D', 15)  # revenue
        worksheet.set_column('E:E', 15)  # cost
        worksheet.set_column('F:F', 15)  # margin
        worksheet.set_column('G:G', 12)  # avg_margin_pct
    
    # Закрыть writer
    writer.close()
    
    logger.info("=" * 80)
    logger.info(f"✅ Excel отчёт создан: {output_file}")
    logger.info(f"Размер файла: {output_file.stat().st_size / 1024:.2f} KB")
    logger.info("=" * 80)
    
    return output_file
