#!/usr/bin/env python3
"""Тестирование загрузки SQL VIEW."""
from pathlib import Path

sql_file = Path(__file__).parent / "queries" / "analytics_queries.sql"
print(f"SQL файл: {sql_file}")
print(f"Существует: {sql_file.exists()}")

if sql_file.exists():
    sql_content = sql_file.read_text(encoding='utf-8')
    print(f"Размер файла: {len(sql_content)} символов")
    
    # Разделить на отдельные запросы (по CREATE OR REPLACE VIEW)
    statements = []
    current_statement = []
    in_multiline_comment = False
    
    for line_num, line in enumerate(sql_content.split('\n'), 1):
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
                print(f"✅ Найдена VIEW: {view_name} (строка {line_num})")
            current_statement = []
    
    print(f"\nВсего найдено VIEW: {len(statements)}")
    print("\nПервые 3 VIEW:")
    for i, stmt in enumerate(statements[:3], 1):
        lines = stmt.split('\n')
        print(f"\n{i}. {lines[0][:80]}...")
