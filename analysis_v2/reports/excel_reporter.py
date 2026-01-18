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
    *,
    ml_anomalous_contracts: Optional[pd.DataFrame] = None,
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
        'bg_color': '#D3D3D3',  # Светло-серый как в v3
        'border': 1,
        'align': 'center',
        'valign': 'vcenter',
        'text_wrap': True,
        'font_name': 'Calibri',
        'font_size': 11,
    })
    
    # Форматы для данных БЕЗ границ (границы только в заголовках)
    currency_format = workbook.add_format({
        'num_format': '#,##0.00 ₽',
    })
    
    percent_format = workbook.add_format({
        'num_format': '0.00%',
    })
    
    number_format = workbook.add_format({
        'num_format': '#,##0',
    })
    
    ml_score_format = workbook.add_format({
        'num_format': '0.0000',
    })
    
    text_format = workbook.add_format({
        'align': 'left',
    })
    
    date_format = workbook.add_format({
        'num_format': 'yyyy-mm-dd',
        'border': 1,
    })

    title_format = workbook.add_format({
        'bold': True,
        'bg_color': '#D9E1F2',
        'border': 1,
    })

    # Точные значения ширины колонок из v3 для каждого листа
    column_widths_v3 = {
        br.SHEET_ANOMALOUS_CONTRACTS: {
            "Регион затрат": 15.71, "Филиал затрат": 13.0, "Регион выручки": 16.71,
            "Филиал выручки": 13.0, "Наименование клиента": 33.71, "Контракт": 10.71,
            "Сегмент": 9.71, "Менеджер ФИО": 29.71, "Стратегический": 16.71,
            "Причина аномалии": 50.71,
        },
        br.SHEET_ANOMALOUS_CHANNELS: {
            "Регион затрат": 15.71, "Филиал затрат": 16.71, "Регион выручки": 13.0,
            "Филиал выручки": 13.0, "Наименование клиента": 50.71, "Контракт": 10.71,
            "Сегмент": 9.71, "Менеджер ФИО": 33.71, "Стратегический канал": 22.71,
            "Канал": 10.71, "Причина аномалии канала": 40.0,
        },
        br.SHEET_PHANTOM_CHANNELS: {
            "Регион затрат": 15.71, "Филиал затрат": 17.71, "Регион выручки": 16.71,
            "Филиал выручки": 17.71, "Наименование клиента": 50.71, "Контракт": 12.71,
            "Сегмент": 9.71, "Менеджер ФИО": 35.71, "Стратегический канал": 22.71,
            "Канал": 10.71,
        },
        br.SHEET_INTERREGIONAL_CONTRACTS: {
            "Регион затрат": 15.71, "Филиал затрат": 13.0, "Регион выручки": 16.71,
            "Филиал выручки": 13.0, "Наименование клиента": 50.71, "Контракт": 10.71,
            "Сегмент": 9.71, "Менеджер ФИО": 30.71, "Суммарный убыток по каналам, руб": 34.71,
            "Кол-во межрегиональных (регион)": 33.71,
        },
        br.SHEET_INTERREGIONAL_LOSS: {
            "Регион затрат": 15.71, "Филиал затрат": 13.0, "Регион выручки": 16.71,
            "Филиал выручки": 13.0, "Наименование клиента": 50.71, "Контракт": 10.71,
            "Сегмент": 9.71, "Менеджер ФИО": 30.71, "Канал": 10.71,
            "Убыток канала (руб)": 21.71,
        },
    }
    
    def _write_table(
        df: pd.DataFrame,
        sheet_name: str,
        *,
        startrow: int = 0,
        column_formats: Optional[dict[str, xlsxwriter.workbook.Format]] = None,
        freeze: bool = True,
    ) -> tuple[xlsxwriter.workbook.Worksheet, int]:
        column_formats = column_formats or {}
        if df.empty:
            if sheet_name not in writer.sheets:
                worksheet = workbook.add_worksheet(sheet_name)
                writer.sheets[sheet_name] = worksheet
            else:
                worksheet = writer.sheets[sheet_name]
            worksheet.write(startrow, 0, "Нет данных", text_format)
            return worksheet, startrow + 2
        df.to_excel(writer, sheet_name=sheet_name, startrow=startrow, index=False)
        worksheet = writer.sheets[sheet_name]
        header_row = startrow
        last_row = header_row + len(df)
        last_col = len(df.columns) - 1
        
        # Устанавливаем высоту строки заголовка как в v3
        worksheet.set_row(header_row, 40.0)
        
        # Получаем точные значения ширины колонок из v3
        sheet_widths = column_widths_v3.get(sheet_name, {})
        
        for col_idx, column in enumerate(df.columns):
            worksheet.write(header_row, col_idx, column, header_format)
            # Используем точную ширину из v3, если есть, иначе автоматический расчёт
            width = sheet_widths.get(column, max(12, min(40, len(str(column)) + 4)))
            fmt = column_formats.get(column)
            worksheet.set_column(col_idx, col_idx, width, fmt)
        worksheet.autofilter(header_row, 0, last_row, last_col)
        if freeze:
            worksheet.freeze_panes(header_row + 1, 0)
        return worksheet, last_row + 2

    # ========================================================================
    # ЛИСТ 00: КАЧЕСТВО ДАННЫХ (СТРУКТУРА V3)
    # ========================================================================
    logger.info("Создание листа: %s", br.SHEET_QUALITY)

    # Форматы для листа 00 (как в v3)
    header_blue = workbook.add_format({
        'bold': True, 'bg_color': '#366092', 'font_color': 'white', 'border': 1
    })
    summary_gray = workbook.add_format({
        'bold': True, 'font_size': 12, 'bg_color': '#E7E6E6', 
        'border': 1, 'align': 'center', 'valign': 'vcenter'
    })
    group_header_blue = workbook.add_format({
        'bold': True, 'font_size': 11, 'bg_color': '#D9E1F2', 
        'border': 1, 'valign': 'vcenter'
    })
    status_ok = workbook.add_format({'bg_color': '#C6EFCE', 'font_color': '#006100', 'border': 1})
    status_warning = workbook.add_format({'bg_color': '#FFEB9C', 'font_color': '#9C6500', 'border': 1})
    status_critical = workbook.add_format({'bg_color': '#F8CBAD', 'font_color': '#9C0006', 'border': 1})
    status_info = workbook.add_format({'bg_color': '#DDEBF7', 'font_color': '#1F4E79', 'border': 1})
    default_cell = workbook.add_format({'border': 1})

    # Получаем данные
    stats = queries.get_basic_stats()
    stats_by_segment = queries.get_stats_by_segment()
    quality_metrics = queries.get_quality_metrics()
    
    # Создаём структуру данных как в v3 с расширенными метриками
    quality_rows = []
    
    # Группа: Общая статистика
    if not stats.empty:
        row = stats.iloc[0]
        total_rows = int(row.get('total_rows', 0))
        unique_contracts = int(row.get('unique_contracts', 0))
        unique_channels = int(row.get('unique_channels', 0))
        unique_clients = int(row.get('unique_clients', 0))
        total_revenue = float(row.get('total_revenue', 0.0))
        total_cost = float(row.get('total_cost', 0.0))
        total_margin = float(row.get('total_margin', 0.0))
        avg_margin_pct = float(row.get('avg_margin_pct', 0.0))
        
        quality_rows.extend([
            {"Критичность": "Инфо", "Группа метрики": "Общая статистика", 
             "Метрика": "Всего строк", "Значение": f"{total_rows:,}".replace(",", " "),
             "Статус": "ℹ️", "Описание": "Общее количество записей в датасете"},
            {"Критичность": "Инфо", "Группа метрики": "Общая статистика",
             "Метрика": "Уникальных контрактов", "Значение": f"{unique_contracts:,}".replace(",", " "),
             "Статус": "ℹ️", "Описание": "Количество уникальных контрактов"},
            {"Критичность": "Инфо", "Группа метрики": "Общая статистика",
             "Метрика": "Уникальных каналов", "Значение": f"{unique_channels:,}".replace(",", " "),
             "Статус": "ℹ️", "Описание": "Количество уникальных каналов"},
            {"Критичность": "Инфо", "Группа метрики": "Общая статистика",
             "Метрика": "Уникальных клиентов", "Значение": f"{unique_clients:,}".replace(",", " "),
             "Статус": "ℹ️", "Описание": "Количество уникальных клиентов"},
            {"Критичность": "Инфо", "Группа метрики": "Общая статистика",
             "Метрика": "Общая выручка", "Значение": f"{total_revenue:,.0f} ₽".replace(",", " "),
             "Статус": "ℹ️", "Описание": "Суммарная выручка по всем контрактам"},
            {"Критичность": "Инфо", "Группа метрики": "Общая статистика",
             "Метрика": "Общие затраты", "Значение": f"{total_cost:,.0f} ₽".replace(",", " "),
             "Статус": "ℹ️", "Описание": "Суммарные затраты по всем контрактам"},
            {"Критичность": "Инфо", "Группа метрики": "Общая статистика",
             "Метрика": "Общая маржа", "Значение": f"{total_margin:,.0f} ₽".replace(",", " "),
             "Статус": "ℹ️", "Описание": "Суммарная маржа по всем контрактам"},
            {"Критичность": "Инфо", "Группа метрики": "Общая статистика",
             "Метрика": "Средняя маржа", "Значение": f"{avg_margin_pct:.1f}%",
             "Статус": "ℹ️", "Описание": "Средняя маржинальность в процентах"},
        ])
    
    # Группа: Статистика по сегментам
    if not stats_by_segment.empty:
        for _, seg_row in stats_by_segment.iterrows():
            segment = seg_row.get('segment', 'Неизвестно')
            contracts = int(seg_row.get('contracts', 0))
            revenue = float(seg_row.get('revenue', 0.0))
            
            quality_rows.append({
                "Критичность": "Инфо",
                "Группа метрики": "Сегменты",
                "Метрика": f"Сегмент: {segment}",
                "Значение": f"{contracts} контрактов, {revenue:,.0f} ₽".replace(",", " "),
                "Статус": "ℹ️",
                "Описание": f"Контракты сегмента {segment}"
            })
    
    # Группа: Метрики качества из SQL
    if not quality_metrics.empty:
        for _, qm_row in quality_metrics.iterrows():
            metric_name = qm_row.get("metric", "")
            count = int(qm_row.get("issue_count", 0))
            amount = float(qm_row.get("issue_amount", 0.0))
            
            # Определяем критичность и статус
            if "Фантом" in metric_name:
                criticality = "Критично"
                status = "🔴"
                group = "Фантомные каналы"
                desc = f"Затраты без выручки по {count} каналам. Убыток {amount:,.0f} ₽. Возможна ошибка!".replace(",", " ")
            elif "Дубликат" in metric_name:
                criticality = "Внимание"
                status = "⚠️"
                group = "Дубликаты"
                desc = f"Обнаружено {count} групп дубликатов"
            elif "Нули" in metric_name or "Пропуски" in metric_name:
                if count == 0:
                    criticality = "Инфо"
                    status = "✅"
                    group = "Полнота данных"
                    desc = f"Проблем не обнаружено"
                else:
                    criticality = "Внимание"
                    status = "⚠️"
                    group = "Полнота данных"
                    desc = f"Обнаружено {count} записей с проблемами"
            elif "Отрицательн" in metric_name:
                if count == 0:
                    criticality = "Инфо"
                    status = "✅"
                    group = "Целостность"
                    desc = "Проблем не обнаружено"
                else:
                    criticality = "Критично"
                    status = "🔴"
                    group = "Целостность"
                    desc = f"Обнаружено {count} записей с отрицательными значениями"
            elif "Несоответствие" in metric_name:
                if count == 0:
                    criticality = "Инфо"
                    status = "✅"
                    group = "Целостность"
                    desc = "Расчёты корректны"
                else:
                    criticality = "Внимание"
                    status = "⚠️"
                    group = "Целостность"
                    desc = f"Обнаружено {count} записей с несоответствием расчётов"
            else:
                criticality = "Инфо"
                status = "ℹ️"
                group = "Проверки"
                desc = f"Проверено: {count} записей"
            
            value_str = f"{count:,}".replace(",", " ")
            if amount > 0:
                value_str += f" ({amount:,.0f} ₽)".replace(",", " ")
            
            quality_rows.append({
                "Критичность": criticality,
                "Группа метрики": group,
                "Метрика": metric_name,
                "Значение": value_str,
                "Статус": status,
                "Описание": desc
            })
    
    quality_df = pd.DataFrame(quality_rows)
    
    # Сортировка как в v3
    criticality_order = {'Критично': 0, 'Внимание': 1, 'Целостность': 2, 'Инфо': 3}
    quality_df['_priority'] = quality_df['Критичность'].map(criticality_order).fillna(99)
    quality_df = quality_df.sort_values(['_priority', 'Группа метрики'], ascending=True)
    quality_df = quality_df.drop(columns=['_priority'])
    
    # Создаём лист
    worksheet = workbook.add_worksheet(br.SHEET_QUALITY)
    writer.sheets[br.SHEET_QUALITY] = worksheet
    
    # Подсчёт статусов для сводки
    ok_count = (quality_df['Статус'] == '✅').sum()
    warning_count = (quality_df['Статус'] == '⚠️').sum()
    critical_count = (quality_df['Статус'] == '🔴').sum()
    info_count = (quality_df['Статус'] == 'ℹ️').sum()
    total_metrics = len(quality_df)
    
    # Строка 0: Сводка (объединённая ячейка)
    worksheet.merge_range(
        0, 0, 0, 5,
        f"СВОДКА: Всего метрик: {total_metrics} | 🔴 Критично: {critical_count} | ⚠️ Внимание: {warning_count} | ✅ OK: {ok_count} | ℹ️ Инфо: {info_count}",
        summary_gray
    )
    
    # Строка 2: Заголовки
    headers = ["Критичность", "Группа метрики", "Метрика", "Значение", "Статус", "Описание"]
    for col_idx, header in enumerate(headers):
        worksheet.write(2, col_idx, header, header_blue)
    
    # Ширина колонок как в v3
    worksheet.set_column(0, 0, 14)  # Критичность
    worksheet.set_column(1, 1, 22)  # Группа метрики
    worksheet.set_column(2, 2, 34)  # Метрика
    worksheet.set_column(3, 3, 16)  # Значение
    worksheet.set_column(4, 4, 8)   # Статус
    worksheet.set_column(5, 5, 60)  # Описание
    
    # Данные с группировкой
    row_num = 3
    current_group = None
    
    for _, data_row in quality_df.iterrows():
        group_value = data_row['Группа метрики']
        
        # Заголовок группы
        if group_value != current_group:
            current_group = group_value
            worksheet.merge_range(
                row_num, 0, row_num, 5,
                f"► {current_group}",
                group_header_blue
            )
            row_num += 1
        
        # Данные строки
        for col_idx, col_name in enumerate(headers):
            cell_value = data_row[col_name]
            cell_format = default_cell
            
            if col_name == 'Статус':
                if cell_value == '✅': cell_format = status_ok
                elif cell_value == '⚠️': cell_format = status_warning
                elif cell_value == '🔴': cell_format = status_critical
                elif cell_value == 'ℹ️': cell_format = status_info
            
            worksheet.write(row_num, col_idx, cell_value, cell_format)
        row_num += 1
    
    # Freeze panes и автофильтр
    worksheet.freeze_panes(3, 0)
    worksheet.autofilter(2, 0, row_num - 1, 5)

    # ========================================================================
    # ЛИСТ 01: АНОМАЛЬНЫЕ КОНТРАКТЫ
    # ========================================================================
    logger.info("Создание листа: %s", br.SHEET_ANOMALOUS_CONTRACTS)

    # Получаем все аномальные контракты из SQL VIEW
    contracts_df = queries.get_anomalous_contracts().copy()
    
    # ИСПРАВЛЕНО: Удаляем NULL колонку contract_ml_score из SQL, добавим реальные данные из ML
    if "contract_ml_score" in contracts_df.columns:
        contracts_df = contracts_df.drop(columns=["contract_ml_score"])
    
    # Если есть ML-результаты, добавляем ML score и приоритизацию
    if ml_anomalous_contracts is not None and not ml_anomalous_contracts.empty:
        logger.info(f"Добавляем ML score к {len(contracts_df)} контрактам из {len(ml_anomalous_contracts)} ML-результатов")
        
        # Удаляем колонки, которые будут добавлены из ML, чтобы избежать конфликтов _x/_y
        cols_to_drop = ["priority_level", "anomaly_priority_score", "top_anomaly_factors", 
                        "is_contract_anomaly", "if_score", "lof_score", "ensemble_score", "anomaly_rank"]
        for col in cols_to_drop:
            if col in contracts_df.columns:
                contracts_df = contracts_df.drop(columns=[col])
        
        # Merge ML scores с основными данными
        if "contract" in contracts_df.columns and "contract" in ml_anomalous_contracts.columns:
            # Выбираем все ML-колонки для merge
            ml_cols = ["contract", "contract_ml_score", "is_contract_anomaly", 
                       "priority_level", "anomaly_priority_score", "top_anomaly_factors"]
            # Оставляем только существующие колонки
            ml_cols = [c for c in ml_cols if c in ml_anomalous_contracts.columns]
            
            ml_scores = ml_anomalous_contracts[ml_cols].copy()
            logger.info(f"ML колонки для merge: {ml_cols}")
            logger.info(f"ML scores диапазон: min={ml_scores['contract_ml_score'].min()}, max={ml_scores['contract_ml_score'].max()}")
            contracts_df = contracts_df.merge(ml_scores, on="contract", how="left")
            logger.info(f"После merge: {len(contracts_df)} строк, колонки: {list(contracts_df.columns)}")
            
            # Заполняем пропуски для контрактов без ML score
            if "contract_ml_score" in contracts_df.columns:
                non_null = contracts_df["contract_ml_score"].notna().sum()
                logger.info(f"ML score не-NULL: {non_null} из {len(contracts_df)}")
                contracts_df["contract_ml_score"] = contracts_df["contract_ml_score"].fillna(0.0)
            if "is_contract_anomaly" in contracts_df.columns:
                contracts_df["is_contract_anomaly"] = contracts_df["is_contract_anomaly"].fillna(0)
            if "priority_level" in contracts_df.columns:
                contracts_df["priority_level"] = contracts_df["priority_level"].fillna("Средний")
            if "anomaly_priority_score" in contracts_df.columns:
                contracts_df["anomaly_priority_score"] = contracts_df["anomaly_priority_score"].fillna(0.0)
            if "top_anomaly_factors" in contracts_df.columns:
                contracts_df["top_anomaly_factors"] = contracts_df["top_anomaly_factors"].fillna("")
    else:
        logger.warning("ML-детекция не выполнялась или пустой результат, ML score = 0")
        # Если ML-детекция не выполнялась, добавляем пустые колонки
        contracts_df["contract_ml_score"] = 0.0
        contracts_df["priority_level"] = "Средний"
        contracts_df["priority_level_display"] = "▲ Средний"
        contracts_df["anomaly_priority_score"] = 0.0
        contracts_df["top_anomaly_factors"] = ""
        contracts_df["unified_explanation"] = "▲ СРЕДНИЙ: " + contracts_df.get("anomaly_reason", "Требуется проверка") + "\n→ Действие: Мониторинг + плановая оптимизация"
    
    logger.info(f"Лист 01: {len(contracts_df)} аномальных контрактов")
    logger.info(f"Колонки до rename: {[c for c in contracts_df.columns if 'priority' in c.lower() or 'unified' in c.lower()]}")
    if not contracts_df.empty:
        contracts_df["avg_margin_pct"] = contracts_df["avg_margin_pct"] / 100
    
    contracts_df = contracts_df.rename(columns={
        "cost_region": "Регион затрат",
        "cost_branch": "Филиал затрат",
        "revenue_region": "Регион выручки",
        "revenue_branch": "Филиал выручки",
        "client": "Наименование клиента",
        "contract": "Контракт",
        "segment": "Сегмент",
        "manager_name": "Менеджер ФИО",
        "is_strategic": "Стратегический",
        "priority_level_display": "Приоритет",  # Используем версию с символами
        "unified_explanation": "Проблема и действие",  # Объединённая колонка для пользователей
        "total_revenue": "Выручка (год), руб",
        "total_cost": "Затраты (год), руб",
        "total_margin": "Маржа контракта (руб)",
        "avg_margin_pct": "Маржа контракта (%)",
        "rent_savings_year": "Суммарный потенциал экономии по аренде (руб/год)",
        "channel_count": "Количество каналов",
        "negative_channels": "Убыточных каналов",
        "positive_channels": "Доходных каналов",
        "rent_anomaly_channels": "Кол-во каналов с аномалией аренды",
        "other_anomaly_channels": "Кол-во каналов с другими аномалиями",
    })
    
    target_cols = list(br.REPORT_COLUMNS_CONTRACTS)
    existing_cols = [c for c in target_cols if c in contracts_df.columns]
    missing_cols = [c for c in target_cols if c not in contracts_df.columns]
    logger.info(f"Колонки после rename: {list(contracts_df.columns)}")
    logger.info(f"Target колонки: {target_cols}")
    logger.info(f"Существующие колонки: {existing_cols}")
    logger.info(f"Отсутствующие колонки: {missing_cols}")
    contracts_df = contracts_df[existing_cols]
    
    _write_table(
        contracts_df,
        br.SHEET_ANOMALOUS_CONTRACTS,
        column_formats={
            "Выручка (год), руб": currency_format,
            "Затраты (год), руб": currency_format,
            "Маржа контракта (руб)": currency_format,
            "Маржа контракта (%)": percent_format,
            "Суммарный потенциал экономии по аренде (руб/год)": currency_format,
        },
    )
    
    # Добавляем условное форматирование для колонки "Приоритет"
    if "Приоритет" in contracts_df.columns:
        worksheet = writer.sheets[br.SHEET_ANOMALOUS_CONTRACTS]
        priority_col_idx = list(contracts_df.columns).index("Приоритет")
        
        # Форматы для разных уровней приоритета
        critical_format = workbook.add_format({
            'bg_color': '#FFC7CE',  # Светло-красный
            'font_color': '#9C0006',  # Тёмно-красный
            'bold': True
        })
        high_format = workbook.add_format({
            'bg_color': '#FFEB9C',  # Светло-жёлтый
            'font_color': '#9C6500',  # Тёмно-жёлтый
            'bold': True
        })
        medium_format = workbook.add_format({
            'bg_color': '#C6EFCE',  # Светло-зелёный
            'font_color': '#006100',  # Тёмно-зелёный
        })
        
        # Применяем условное форматирование
        # Строка 0 = заголовок, строка 1 = первая строка данных
        first_data_row = 1
        last_row = len(contracts_df)  # последняя строка данных
        worksheet.conditional_format(first_data_row, priority_col_idx, last_row, priority_col_idx, {
            'type': 'text',
            'criteria': 'containing',
            'value': 'Критический',
            'format': critical_format
        })
        worksheet.conditional_format(first_data_row, priority_col_idx, last_row, priority_col_idx, {
            'type': 'text',
            'criteria': 'containing',
            'value': 'Высокий',
            'format': high_format
        })
        worksheet.conditional_format(first_data_row, priority_col_idx, last_row, priority_col_idx, {
            'type': 'text',
            'criteria': 'containing',
            'value': 'Средний',
            'format': medium_format
        })

    # ========================================================================
    # ЛИСТ 02: АНОМАЛЬНЫЕ КАНАЛЫ (v4 enhanced)
    # ========================================================================
    logger.info("Создание листа: %s", br.SHEET_ANOMALOUS_CHANNELS)

    # Используем улучшенную детекцию с многоуровневой фильтрацией
    try:
        all_channels = queries.db.query_to_pandas("SELECT * FROM channels_with_rent_anomalies")
    except:
        all_channels = queries.get_anomalous_channels().copy()
    
    logger.info(f"Всего каналов для анализа: {len(all_channels)}")
    
    # Применяем многоуровневую фильтрацию (v4 enhanced)
    from analysis_v2.ml.rent_anomaly_detection import filter_rent_anomalies_multilevel, add_rent_priority_columns
    
    channels_df = filter_rent_anomalies_multilevel(all_channels)
    
    # Добавляем колонки приоритета и объяснения
    if not channels_df.empty:
        channels_df = add_rent_priority_columns(channels_df)
    
    logger.info(f"Аномальных каналов после многоуровневой фильтрации: {len(channels_df)}")
    if not channels_df.empty:
        channels_df["avg_margin_pct"] = channels_df["avg_margin_pct"] / 100
        channels_df["rent_deviation_ratio"] = channels_df.get("rent_deviation_ratio", 0).fillna(0)
        
        # ИСПРАВЛЕНО: Генерируем колонку "Причина аномалии канала" если её нет
        if "channel_anomaly_reason" not in channels_df.columns:
            def get_channel_reason(row):
                is_phantom = row.get("is_phantom", False)
                is_neg_margin = row.get("is_negative_margin", False) or row.get("has_negative_margin", False)
                rent_anomaly = row.get("rent_anomaly_flag", False)
                if is_phantom:
                    return "Фантомный канал (выручка = 0)"
                elif is_neg_margin and rent_anomaly:
                    return "Убыточный канал с завышенной арендой"
                elif is_neg_margin:
                    return "Убыточный канал"
                elif rent_anomaly:
                    return "Завышенная аренда"
                else:
                    return "Нормальный канал"
            channels_df["channel_anomaly_reason"] = channels_df.apply(get_channel_reason, axis=1)
        
        # ИСПРАВЛЕНО: Конвертируем булевы колонки в 0/1
        bool_cols = ["rent_anomaly_flag", "is_negative_margin", "is_phantom", "is_interregional", "rent_anomaly_ml", "rent_anomaly_iqr"]
        for col in bool_cols:
            if col in channels_df.columns:
                channels_df[col] = channels_df[col].astype(int)
    
    # Добавляем флаг "Канал аномального контракта" (проверяем наличие контракта в аномальных)
    if not channels_df.empty and 'contract' in channels_df.columns:
        try:
            anomalous_contracts = queries.db.query_to_pandas(
                "SELECT DISTINCT contract FROM contracts_with_anomalies WHERE is_contract_anomaly = 1"
            )
            channels_df['is_anomalous_contract_channel'] = channels_df['contract'].isin(
                anomalous_contracts['contract']
            ).astype(int)
        except:
            channels_df['is_anomalous_contract_channel'] = 0
    
    channels_df = channels_df.rename(columns={
        "cost_region": "Регион затрат",
        "cost_branch": "Филиал затрат",
        "revenue_region": "Регион выручки",
        "revenue_branch": "Филиал выручки",
        "client": "Наименование клиента",
        "contract": "Контракт",
        "segment": "Сегмент",
        "manager_name": "Менеджер ФИО",
        "channel": "Канал",
        "service_type": "Тип Сервиса",
        "resource_type": "Тип ресурса",
        "supplier_name": "Поставщик (наименование НФС)",
        "is_strategic": "Стратегический канал",
        "is_anomalous_contract_channel": "Канал аномального контракта",  # НОВОЕ
        "rent_priority_level_display": "Приоритет",  # НОВОЕ: ■ Критический / ● Высокий / ▲ Средний
        "rent_unified_explanation": "Проблема и действие",  # НОВОЕ: объединённое объяснение
        "rent_avg": "Стоимость аренды 1C",
        "total_cost": "Затраты по каналу (год), руб",
        "total_margin": "Маржа канала (руб)",
        "avg_margin_pct": "Маржа канала (%)",
        "loss_amount": "Убыток канала (руб)",
        "contract_total_revenue": "Выручка контракта (год), руб",
        "rent_savings_month": "Потенциал экономии, руб/мес",
        "rent_savings_year": "Потенциал экономии, руб/год",
        "rent_group_median": "Медиана группы, руб/мес",
        "rent_deviation_ratio": "Отклонение к медиане, раз",
        "rent_group_upper": "Верхний порог (IQR), руб/мес",
        "channel_revenue_share": "Доля канала в выручке контракта, %",
        "months_in_data": "Месяцев в данных",
    })
    
    # Добавляем недостающие колонки ПОСЛЕ переименования
    if not channels_df.empty:
        if "Стратегический канал" not in channels_df.columns:
            channels_df["Стратегический канал"] = 0
        if "Канал аномального контракта" not in channels_df.columns:
            channels_df["Канал аномального контракта"] = 0
        if "Приоритет" not in channels_df.columns:
            channels_df["Приоритет"] = "▲ Средний"
        if "Проблема и действие" not in channels_df.columns:
            channels_df["Проблема и действие"] = "Информация недоступна"
    
    target_cols = list(br.REPORT_COLUMNS_CHANNELS)
    existing_cols = [c for c in target_cols if c in channels_df.columns]
    channels_df = channels_df[existing_cols]
    
    _write_table(
        channels_df,
        br.SHEET_ANOMALOUS_CHANNELS,
        column_formats={
            "Затраты по каналу (год), руб": currency_format,
            "Маржа канала (руб)": currency_format,
            "Маржа канала (%)": percent_format,
            "Убыток канала (руб)": currency_format,
            "Потенциал экономии, руб/мес": currency_format,
            "Потенциал экономии, руб/год": currency_format,
            "Стоимость аренды 1C": currency_format,
            "Выручка контракта (год), руб": currency_format,
            "Медиана группы, руб/мес": currency_format,
            "Верхний порог (IQR), руб/мес": currency_format,
            "Отклонение к медиане, раз": number_format,
            "Доля канала в выручке контракта, %": percent_format,
        },
    )
    
    # Добавляем условное форматирование для колонки "Приоритет" (аналогично листу 01)
    if "Приоритет" in channels_df.columns and not channels_df.empty:
        worksheet = writer.sheets[br.SHEET_ANOMALOUS_CHANNELS]
        priority_col_idx = list(channels_df.columns).index("Приоритет")
        
        # Форматы для разных уровней приоритета
        critical_format = workbook.add_format({
            'bg_color': '#FFC7CE',  # Светло-красный
            'font_color': '#9C0006',  # Тёмно-красный
            'bold': True
        })
        high_format = workbook.add_format({
            'bg_color': '#FFEB9C',  # Светло-жёлтый
            'font_color': '#9C6500',  # Тёмно-жёлтый
            'bold': True
        })
        medium_format = workbook.add_format({
            'bg_color': '#C6EFCE',  # Светло-зелёный
            'font_color': '#006100',  # Тёмно-зелёный
        })
        
        # Применяем условное форматирование (начиная с первой строки данных)
        first_data_row = 1
        last_row = len(channels_df)
        worksheet.conditional_format(first_data_row, priority_col_idx, last_row, priority_col_idx, {
            'type': 'text',
            'criteria': 'containing',
            'value': 'Критический',
            'format': critical_format
        })
        worksheet.conditional_format(first_data_row, priority_col_idx, last_row, priority_col_idx, {
            'type': 'text',
            'criteria': 'containing',
            'value': 'Высокий',
            'format': high_format
        })
        worksheet.conditional_format(first_data_row, priority_col_idx, last_row, priority_col_idx, {
            'type': 'text',
            'criteria': 'containing',
            'value': 'Средний',
            'format': medium_format
        })

    # ========================================================================
    # ЛИСТ 03: ФАНТОМНЫЕ КАНАЛЫ
    # ========================================================================
    logger.info("Создание листа: %s", br.SHEET_PHANTOM_CHANNELS)

    phantom_df = queries.get_anomalous_channels().copy()
    
    # ИСПРАВЛЕНО: Конвертируем булевы колонки в int СРАЗУ после получения данных
    if not phantom_df.empty:
        bool_cols = ["is_phantom", "rent_anomaly_flag", "is_negative_margin"]
        for col in bool_cols:
            if col in phantom_df.columns:
                phantom_df[col] = phantom_df[col].fillna(False).astype(int)
    
    phantom_df = phantom_df[phantom_df.get("is_phantom", 0) == 1] if not phantom_df.empty else phantom_df
    
    if not phantom_df.empty:
        phantom_df["avg_margin_pct"] = phantom_df["avg_margin_pct"] / 100
        phantom_df["Стратегический канал"] = 0  # Добавляем колонку для соответствия v3
    
    phantom_df = phantom_df.rename(columns={
        "cost_region": "Регион затрат",
        "cost_branch": "Филиал затрат",
        "revenue_region": "Регион выручки",
        "revenue_branch": "Филиал выручки",
        "client": "Наименование клиента",
        "contract": "Контракт",
        "segment": "Сегмент",
        "manager_name": "Менеджер ФИО",
        "channel": "Канал",
        "service_type": "Тип Сервиса",
        "resource_type": "Тип ресурса",
        "supplier_name": "Поставщик (наименование НФС)",
        "loss_amount": "Убыток канала (руб)",
        "channel_revenue": "Выручка по каналу (год), руб",
        "total_cost": "Затраты по каналу (год), руб",
        "total_margin": "Маржа канала (руб)",
        "avg_margin_pct": "Маржа канала (%)",
        "rent_avg": "Стоимость аренды 1C",
        "contract_total_revenue": "Выручка контракта (год), руб",
        "channel_revenue_share": "Доля канала в выручке контракта, %",
        "is_phantom": "Флаг_фантомный",
        "rent_anomaly_flag": "Флаг_аномалия_аренды",
        "is_negative_margin": "Флаг_аномалия_канала",
    })
    
    target_cols = list(br.REPORT_COLUMNS_PHANTOM)
    existing_cols = [c for c in target_cols if c in phantom_df.columns]
    phantom_df = phantom_df[existing_cols]
    
    _write_table(
        phantom_df,
        br.SHEET_PHANTOM_CHANNELS,
        column_formats={
            "Убыток канала (руб)": currency_format,
            "Выручка по каналу (год), руб": currency_format,
            "Затраты по каналу (год), руб": currency_format,
            "Маржа канала (руб)": currency_format,
            "Маржа канала (%)": percent_format,
            "Стоимость аренды 1C": currency_format,
            "Выручка контракта (год), руб": currency_format,
            "Доля канала в выручке контракта, %": percent_format,
        },
    )

    # ========================================================================
    # ЛИСТ 04: МЕЖРЕГИОНАЛЬНЫЕ УБЫТОЧНЫЕ КОНТРАКТЫ
    # ========================================================================
    logger.info("Создание листа: %s", br.SHEET_INTERREGIONAL_CONTRACTS)

    # Получаем данные из v_contracts_summary с новыми колонками
    contracts_df = queries.get_contracts_summary()
    
    if not contracts_df.empty:
        # Фильтр: контракты с межрегиональными/межфилиальными убыточными каналами
        # v3 логика: контракт попадает в отчёт, если у него есть хотя бы 1 убыточный межгео канал
        # interregional_count и interbranch_count уже считают ТОЛЬКО убыточные межгео каналы
        has_interreg = contracts_df.get("interregional_count", 0) > 0
        has_interbranch = contracts_df.get("interbranch_count", 0) > 0
        
        # Контракт должен иметь хотя бы 1 убыточный межгео канал
        interreg_contracts_df = contracts_df[has_interreg | has_interbranch].copy()
        
        logger.info(f"Межрегиональных убыточных контрактов: {len(interreg_contracts_df)}")
    else:
        interreg_contracts_df = pd.DataFrame()
        logger.info("Нет данных для межрегиональных контрактов")
    
    if not interreg_contracts_df.empty:
        interreg_contracts_df["avg_margin_pct"] = interreg_contracts_df["avg_margin_pct"] / 100
    
    interreg_contracts_df = interreg_contracts_df.rename(columns={
        "cost_region": "Регион затрат",
        "cost_branch": "Филиал затрат",
        "revenue_region": "Регион выручки",
        "revenue_branch": "Филиал выручки",
        "client": "Наименование клиента",
        "contract": "Контракт",
        "segment": "Сегмент",
        "manager_name": "Менеджер ФИО",
        "total_loss": "Суммарный убыток по каналам, руб",
        "interregional_count": "Кол-во межрегиональных (регион)",
        "interbranch_count": "Кол-во межфилиальных",
        "total_margin": "Маржа контракта (руб)",
        "total_revenue": "Выручка (год), руб",
        "total_cost": "Затраты (год), руб",
        "avg_margin_pct": "Маржа контракта (%)",
        "is_strategic": "Стратегический",  # ИСПРАВЛЕНО: используем is_strategic (0/1) вместо contract_status (текст)
    })
    
    target_cols = list(br.REPORT_COLUMNS_INTERREG_CONTRACTS)
    existing_cols = [c for c in target_cols if c in interreg_contracts_df.columns]
    interreg_contracts_df = interreg_contracts_df[existing_cols]
    
    _write_table(
        interreg_contracts_df,
        br.SHEET_INTERREGIONAL_CONTRACTS,
        column_formats={
            "Суммарный убыток по каналам, руб": currency_format,
            "Маржа контракта (руб)": currency_format,
            "Выручка (год), руб": currency_format,
            "Затраты (год), руб": currency_format,
            "Маржа контракта (%)": percent_format,
        },
    )

    # ========================================================================
    # ЛИСТ 05: МЕЖРЕГИОНАЛЬНЫЕ УБЫТОЧНЫЕ КАНАЛЫ
    # ========================================================================
    logger.info("Создание листа: %s", br.SHEET_INTERREGIONAL_LOSS)

    # Логика v3: фильтруем межрегиональные убыточные каналы напрямую
    # v3: inter_channels = channels[(is_loss) & (inter_reg | inter_br)]
    
    all_channels_detail = queries.get_contract_channels_detail().copy()
    if not all_channels_detail.empty:
        is_loss = all_channels_detail.get("total_margin", 0) < 0
        is_interregional = all_channels_detail.get("is_interregional", 0) == 1
        is_interbranch = all_channels_detail.get("is_interbranch", 0) == 1
        is_inter_geo = is_interregional | is_interbranch
        # v3 НЕ исключает фантомные каналы (revenue=0) для межрегиональных листов!
        interreg_channels_df = all_channels_detail[is_loss & is_inter_geo].copy()
    else:
        interreg_channels_df = pd.DataFrame()
    
    logger.info(f"Межрегиональных убыточных каналов: {len(interreg_channels_df)}")
    
    if not interreg_channels_df.empty:
        interreg_channels_df["avg_margin_pct"] = interreg_channels_df["avg_margin_pct"] / 100
        
        # ИСПРАВЛЕНО: Конвертируем булевы колонки в 0/1
        bool_cols = ["is_interregional", "is_interbranch"]
        for col in bool_cols:
            if col in interreg_channels_df.columns:
                interreg_channels_df[col] = interreg_channels_df[col].astype(int)
    
    interreg_channels_df = interreg_channels_df.rename(columns={
        "cost_region": "Регион затрат",
        "cost_branch": "Филиал затрат",
        "revenue_region": "Регион выручки",
        "revenue_branch": "Филиал выручки",
        "client": "Наименование клиента",
        "contract": "Контракт",
        "segment": "Сегмент",
        "manager_name": "Менеджер ФИО",
        "channel": "Канал",
        "loss_amount": "Убыток канала (руб)",
        "channel_revenue": "Выручка по каналу (год), руб",
        "total_cost": "Затраты по каналу (год), руб",
        "total_margin": "Маржа канала (руб)",
        "avg_margin_pct": "Маржа канала (%)",
        "is_interregional": "Флаг_межрегиональный",
        "is_interbranch": "Флаг_межфилиальный",  # ИСПРАВЛЕНО: правильный маппинг
        "is_strategic": "Стратегический",  # ИСПРАВЛЕНО: добавлена колонка
    })
    
    target_cols = list(br.REPORT_COLUMNS_INTERREG_CHANNELS)
    existing_cols = [c for c in target_cols if c in interreg_channels_df.columns]
    interreg_channels_df = interreg_channels_df[existing_cols]
    
    _write_table(
        interreg_channels_df,
        br.SHEET_INTERREGIONAL_LOSS,
        column_formats={
            "Убыток канала (руб)": currency_format,
            "Выручка по каналу (год), руб": currency_format,
            "Затраты по каналу (год), руб": currency_format,
            "Маржа канала (руб)": currency_format,
            "Маржа канала (%)": percent_format,
        },
    )

    
    # Закрыть writer
    writer.close()
    
    logger.info("=" * 80)
    logger.info(f"✅ Excel отчёт создан: {output_file}")
    logger.info(f"Размер файла: {output_file.stat().st_size / 1024:.2f} KB")
    logger.info("=" * 80)
    
    return output_file
