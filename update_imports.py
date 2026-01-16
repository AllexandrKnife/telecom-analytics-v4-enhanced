"""
Скрипт обновления импортов после рефакторинга структуры.
Выполняет Фазу 2: автоматическое обновление всех импортов.
"""
import re
from pathlib import Path
from typing import Dict, List, Tuple

PROJECT_ROOT = Path(__file__).parent

# Маппинг старых импортов на новые
IMPORT_MAPPINGS = {
    # ML-модули переехали в ml/
    "from analysis_v2.core.anomaly_detection": "from analysis_v2.ml.anomaly_detection",
    "from analysis_v2.core.rent_anomaly_detection": "from analysis_v2.ml.rent_anomaly_detection",
    "import analysis_v2.core.anomaly_detection": "import analysis_v2.ml.anomaly_detection",
    "import analysis_v2.core.rent_anomaly_detection": "import analysis_v2.ml.rent_anomaly_detection",
    
    # Переименованные файлы
    "from analysis_v2.core.data_validation": "from analysis_v2.core.validation",
    "import analysis_v2.core.data_validation": "import analysis_v2.core.validation",
    "from analysis_v2.reports.conditional_formatting": "from analysis_v2.reports.formatters",
    "import analysis_v2.reports.conditional_formatting": "import analysis_v2.reports.formatters",
    
    # tools/main_pipeline.py → scripts/run_pipeline.py
    "from tools.main_pipeline": "from scripts.run_pipeline",
    "import tools.main_pipeline": "import scripts.run_pipeline",
}

def find_python_files() -> List[Path]:
    """Находит все Python файлы в проекте."""
    python_files = []
    
    # Ищем в основных директориях
    search_dirs = [
        PROJECT_ROOT / "analysis_v2",
        PROJECT_ROOT / "scripts",
        PROJECT_ROOT / "tests",
        PROJECT_ROOT / "tools",  # Если ещё остались файлы
    ]
    
    for search_dir in search_dirs:
        if search_dir.exists():
            python_files.extend(search_dir.rglob("*.py"))
    
    return python_files

def update_imports_in_file(file_path: Path) -> Tuple[int, List[str]]:
    """
    Обновляет импорты в файле.
    
    Returns:
        (количество замен, список изменений)
    """
    try:
        content = file_path.read_text(encoding="utf-8")
        original_content = content
        changes = []
        
        for old_import, new_import in IMPORT_MAPPINGS.items():
            if old_import in content:
                content = content.replace(old_import, new_import)
                changes.append(f"{old_import} → {new_import}")
        
        if content != original_content:
            file_path.write_text(content, encoding="utf-8")
            return len(changes), changes
        
        return 0, []
        
    except Exception as e:
        print(f"  ❌ Ошибка в {file_path}: {e}")
        return 0, []

def update_sql_paths():
    """Обновляет пути к SQL файлам в database.py и queries.py."""
    print("\n📊 Обновление путей к SQL...")
    
    files_to_update = [
        PROJECT_ROOT / "analysis_v2" / "core" / "database.py",
        PROJECT_ROOT / "analysis_v2" / "core" / "queries.py",
    ]
    
    for file_path in files_to_update:
        if not file_path.exists():
            continue
            
        content = file_path.read_text(encoding="utf-8")
        original = content
        
        # Обновляем пути к SQL
        content = content.replace('/ "queries" /', '/ "sql" / "legacy" /')
        content = content.replace('"queries/analytics_queries.sql"', '"sql/legacy/analytics_queries.sql"')
        content = content.replace("'queries/analytics_queries.sql'", "'sql/legacy/analytics_queries.sql'")
        
        if content != original:
            file_path.write_text(content, encoding="utf-8")
            print(f"  ✅ {file_path.relative_to(PROJECT_ROOT)}")

def main():
    """Главная функция обновления импортов."""
    print("=" * 70)
    print("🔄 ОБНОВЛЕНИЕ ИМПОРТОВ - ФАЗА 2")
    print("=" * 70)
    
    python_files = find_python_files()
    print(f"\n📁 Найдено {len(python_files)} Python файлов")
    
    total_changes = 0
    updated_files = []
    
    print("\n🔧 Обновление импортов...")
    for file_path in python_files:
        count, changes = update_imports_in_file(file_path)
        if count > 0:
            total_changes += count
            updated_files.append((file_path, changes))
            rel_path = file_path.relative_to(PROJECT_ROOT)
            print(f"  ✅ {rel_path} ({count} замен)")
            for change in changes:
                print(f"     • {change}")
    
    update_sql_paths()
    
    print("\n" + "=" * 70)
    print(f"✅ ФАЗА 2 ЗАВЕРШЕНА!")
    print(f"   Обновлено файлов: {len(updated_files)}")
    print(f"   Всего замен: {total_changes}")
    print("=" * 70)
    
    if updated_files:
        print("\n📝 Изменённые файлы:")
        for file_path, _ in updated_files:
            print(f"  • {file_path.relative_to(PROJECT_ROOT)}")
    
    print("\nСледующие шаги:")
    print("1. Проверьте изменения: git diff")
    print("2. Запустите тесты: pytest tests/")
    print("3. Запустите пайплайн: python scripts/run_pipeline.py")

if __name__ == "__main__":
    main()
