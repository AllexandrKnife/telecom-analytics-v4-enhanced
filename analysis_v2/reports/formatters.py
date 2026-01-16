"""Модуль для работы с условным форматированием Excel.

Портировано из v3 для достижения 100% визуальной эквивалентности отчётов.
"""
from pathlib import Path
import copy

from loguru import logger


def apply_conditional_formatting_from_golden(
    output_path: Path,
    golden_path: Path,
) -> None:
    """Копирует conditional formatting из эталонного файла.
    
    Этот метод позволяет сохранить визуальное форматирование (цветовые шкалы,
    иконки, правила выделения) из эталонного отчёта v3.
    
    Args:
        output_path: Путь к сгенерированному файлу v4
        golden_path: Путь к эталонному файлу v3
        
    Raises:
        FileNotFoundError: Если эталонный файл не найден
        ImportError: Если openpyxl не установлен
    """
    if not golden_path.exists():
        logger.warning(
            f"⚠️ Эталонный файл не найден: {golden_path}. "
            "Conditional formatting не будет применено."
        )
        return
    
    if not output_path.exists():
        logger.error(f"❌ Выходной файл не найден: {output_path}")
        return
    
    try:
        from openpyxl import load_workbook
    except ImportError:
        logger.error(
            "❌ openpyxl не установлен. Установите: pip install openpyxl"
        )
        return
    
    logger.info("=" * 80)
    logger.info("КОПИРОВАНИЕ CONDITIONAL FORMATTING ИЗ ЭТАЛОНА")
    logger.info("=" * 80)
    logger.info(f"Эталон: {golden_path.name}")
    logger.info(f"Целевой файл: {output_path.name}")
    
    try:
        # Загрузка workbook'ов
        logger.debug("Загрузка эталонного файла...")
        wb_golden = load_workbook(golden_path)
        
        logger.debug("Загрузка целевого файла...")
        wb_output = load_workbook(output_path)
        
        sheets_processed = 0
        rules_copied = 0
        
        # Копирование правил для каждого листа
        for sheet_name in wb_output.sheetnames:
            if sheet_name not in wb_golden.sheetnames:
                logger.debug(f"Лист '{sheet_name}' отсутствует в эталоне, пропускаем")
                continue
            
            ws_output = wb_output[sheet_name]
            ws_golden = wb_golden[sheet_name]
            
            # Получаем правила conditional formatting из эталона
            rules_map = ws_golden.conditional_formatting._cf_rules
            
            if not rules_map:
                logger.debug(f"Лист '{sheet_name}': нет правил форматирования")
                continue
            
            sheet_rules = 0
            
            # Копируем каждое правило
            for sqref, rules in rules_map.items():
                for rule in rules:
                    try:
                        # Создаём глубокую копию правила
                        rule_copy = copy.deepcopy(rule)
                        
                        # Добавляем правило в целевой лист
                        ws_output.conditional_formatting.add(str(sqref), rule_copy)
                        
                        sheet_rules += 1
                        rules_copied += 1
                    except Exception as e:
                        logger.warning(
                            f"⚠️ Не удалось скопировать правило для '{sheet_name}' "
                            f"(диапазон {sqref}): {e}"
                        )
            
            if sheet_rules > 0:
                logger.debug(f"Лист '{sheet_name}': скопировано {sheet_rules} правил")
                sheets_processed += 1
        
        # Сохранение изменений
        logger.debug("Сохранение изменений...")
        wb_output.save(output_path)
        
        logger.info("=" * 80)
        logger.info("✅ CONDITIONAL FORMATTING ПРИМЕНЕНО")
        logger.info(f"Обработано листов: {sheets_processed}")
        logger.info(f"Скопировано правил: {rules_copied}")
        logger.info("=" * 80)
        
    except Exception as e:
        logger.error(f"❌ Ошибка при копировании conditional formatting: {e}")
        logger.exception("Детали ошибки:")
        raise


def apply_conditional_formatting_programmatically(
    output_path: Path,
    sheet_name: str,
    rules: list[dict],
) -> None:
    """Применяет conditional formatting программно (альтернативный метод).
    
    Этот метод позволяет определить правила форматирования в коде,
    без необходимости эталонного файла.
    
    Args:
        output_path: Путь к файлу Excel
        sheet_name: Название листа
        rules: Список правил форматирования
        
    Example:
        rules = [
            {
                'type': 'colorScale',
                'range': 'H2:H100',
                'colors': ['FF0000', 'FFFF00', '00FF00'],  # Красный → Жёлтый → Зелёный
            },
            {
                'type': 'dataBar',
                'range': 'I2:I100',
                'color': '638EC6',  # Синий
            },
        ]
    """
    try:
        from openpyxl import load_workbook
        from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
    except ImportError:
        logger.error("❌ openpyxl не установлен")
        return
    
    if not output_path.exists():
        logger.error(f"❌ Файл не найден: {output_path}")
        return
    
    logger.info(f"Применение программных правил к листу '{sheet_name}'...")
    
    try:
        wb = load_workbook(output_path)
        
        if sheet_name not in wb.sheetnames:
            logger.error(f"❌ Лист '{sheet_name}' не найден")
            return
        
        ws = wb[sheet_name]
        
        for rule_config in rules:
            rule_type = rule_config.get('type')
            cell_range = rule_config.get('range')
            
            if rule_type == 'colorScale':
                # Цветовая шкала (например, для маржи)
                colors = rule_config.get('colors', ['FF0000', 'FFFF00', '00FF00'])
                rule = ColorScaleRule(
                    start_type='min',
                    start_color=colors[0],
                    mid_type='percentile',
                    mid_value=50,
                    mid_color=colors[1],
                    end_type='max',
                    end_color=colors[2],
                )
                ws.conditional_formatting.add(cell_range, rule)
                logger.debug(f"  Добавлена цветовая шкала: {cell_range}")
                
            elif rule_type == 'dataBar':
                # Гистограмма (например, для выручки)
                color = rule_config.get('color', '638EC6')
                rule = DataBarRule(
                    start_type='min',
                    end_type='max',
                    color=color,
                )
                ws.conditional_formatting.add(cell_range, rule)
                logger.debug(f"  Добавлена гистограмма: {cell_range}")
        
        wb.save(output_path)
        logger.info(f"✅ Применено {len(rules)} правил к листу '{sheet_name}'")
        
    except Exception as e:
        logger.error(f"❌ Ошибка при применении правил: {e}")
        logger.exception("Детали ошибки:")
