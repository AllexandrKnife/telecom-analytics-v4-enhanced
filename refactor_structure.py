"""
Скрипт рефакторинга структуры проекта на оптимизированную архитектуру.
Выполняет Фазу 1: создание папок и перемещение файлов через git.
"""
import os
import shutil
from pathlib import Path
import subprocess

PROJECT_ROOT = Path(__file__).parent

def run_git_command(cmd: list[str]) -> tuple[int, str]:
    """Выполняет git команду и возвращает результат."""
    result = subprocess.run(
        cmd,
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        shell=True
    )
    return result.returncode, result.stdout + result.stderr

def create_directories():
    """Создаёт новую структуру папок."""
    print("📁 Создание новой структуры папок...")
    
    dirs = [
        "analysis_v2/ml",
        "sql/views",
        "sql/migrations",
        "data/input",
        "data/output",
        "data/cache",
        "data/fixtures",
        "tests/unit",
        "tests/integration",
        "tests/regression/fixtures",
        "scripts/utils",
    ]
    
    for dir_path in dirs:
        full_path = PROJECT_ROOT / dir_path
        full_path.mkdir(parents=True, exist_ok=True)
        print(f"  ✅ {dir_path}")
    
    # Создаём __init__.py для новых пакетов
    init_files = [
        "analysis_v2/ml/__init__.py",
        "tests/__init__.py",
        "tests/unit/__init__.py",
        "tests/integration/__init__.py",
        "tests/regression/__init__.py",
    ]
    
    for init_file in init_files:
        full_path = PROJECT_ROOT / init_file
        if not full_path.exists():
            full_path.write_text('"""Package initialization."""\n')
            print(f"  ✅ {init_file}")

def move_ml_modules():
    """Перемещает ML-модули в analysis_v2/ml/."""
    print("\n🤖 Перемещение ML-модулей...")
    
    moves = [
        ("analysis_v2/core/anomaly_detection.py", "analysis_v2/ml/anomaly_detection.py"),
        ("analysis_v2/core/rent_anomaly_detection.py", "analysis_v2/ml/rent_anomaly_detection.py"),
    ]
    
    for src, dst in moves:
        src_path = PROJECT_ROOT / src
        dst_path = PROJECT_ROOT / dst
        
        if src_path.exists():
            # Используем git mv для сохранения истории
            code, output = run_git_command(["git", "mv", str(src_path), str(dst_path)])
            if code == 0:
                print(f"  ✅ {src} → {dst}")
            else:
                # Fallback: обычное перемещение
                shutil.move(str(src_path), str(dst_path))
                print(f"  ⚠️  {src} → {dst} (без git)")
        else:
            print(f"  ⏭️  {src} не найден")

def move_sql_files():
    """Перемещает SQL файлы в sql/."""
    print("\n📊 Перемещение SQL файлов...")
    
    # Создаём sql/legacy для старых файлов
    legacy_dir = PROJECT_ROOT / "sql" / "legacy"
    legacy_dir.mkdir(parents=True, exist_ok=True)
    
    moves = [
        ("queries/analytics_queries.sql", "sql/legacy/analytics_queries.sql"),
        ("queries/margin_calculation_prototype.sql", "sql/legacy/margin_calculation_prototype.sql"),
    ]
    
    for src, dst in moves:
        src_path = PROJECT_ROOT / src
        dst_path = PROJECT_ROOT / dst
        
        if src_path.exists():
            code, output = run_git_command(["git", "mv", str(src_path), str(dst_path)])
            if code == 0:
                print(f"  ✅ {src} → {dst}")
            else:
                shutil.move(str(src_path), str(dst_path))
                print(f"  ⚠️  {src} → {dst} (без git)")
        else:
            print(f"  ⏭️  {src} не найден")

def consolidate_scripts():
    """Консолидирует scripts/ и tools/."""
    print("\n🔧 Консолидация scripts/...")
    
    # Переименовываем main_pipeline.py
    main_pipeline = PROJECT_ROOT / "tools" / "main_pipeline.py"
    run_pipeline = PROJECT_ROOT / "scripts" / "run_pipeline.py"
    
    if main_pipeline.exists():
        code, output = run_git_command(["git", "mv", str(main_pipeline), str(run_pipeline)])
        if code == 0:
            print(f"  ✅ tools/main_pipeline.py → scripts/run_pipeline.py")
        else:
            shutil.move(str(main_pipeline), str(run_pipeline))
            print(f"  ⚠️  tools/main_pipeline.py → scripts/run_pipeline.py (без git)")
    
    # Перемещаем утилиты из tools/ в scripts/utils/
    tools_dir = PROJECT_ROOT / "tools"
    utils_dir = PROJECT_ROOT / "scripts" / "utils"
    
    if tools_dir.exists():
        for file in tools_dir.glob("*.py"):
            if file.name not in ["__init__.py", "main_pipeline.py"]:
                dst = utils_dir / file.name
                code, output = run_git_command(["git", "mv", str(file), str(dst)])
                if code == 0:
                    print(f"  ✅ tools/{file.name} → scripts/utils/{file.name}")
                else:
                    if file.exists():
                        shutil.move(str(file), str(dst))
                        print(f"  ⚠️  tools/{file.name} → scripts/utils/{file.name} (без git)")

def rename_files():
    """Переименовывает файлы согласно новой структуре."""
    print("\n📝 Переименование файлов...")
    
    renames = [
        ("analysis_v2/core/data_validation.py", "analysis_v2/core/validation.py"),
        ("analysis_v2/reports/conditional_formatting.py", "analysis_v2/reports/formatters.py"),
    ]
    
    for src, dst in renames:
        src_path = PROJECT_ROOT / src
        dst_path = PROJECT_ROOT / dst
        
        if src_path.exists():
            code, output = run_git_command(["git", "mv", str(src_path), str(dst_path)])
            if code == 0:
                print(f"  ✅ {src} → {dst}")
            else:
                shutil.move(str(src_path), str(dst_path))
                print(f"  ⚠️  {src} → {dst} (без git)")
        else:
            print(f"  ⏭️  {src} не найден")

def create_readme():
    """Создаёт README для новой структуры."""
    print("\n📄 Создание документации...")
    
    readme_content = """# Рефакторинг структуры проекта

## Статус: Фаза 1 завершена ✅

### Выполнено:
- ✅ Создана новая структура папок (ml/, sql/, data/, tests/)
- ✅ Перемещены ML-модули в analysis_v2/ml/
- ✅ Перемещены SQL файлы в sql/legacy/
- ✅ Консолидированы scripts/ и tools/
- ✅ Переименованы файлы (validation.py, formatters.py)

### Следующие шаги:
- ⏳ Фаза 2: Обновить импорты во всех файлах
- ⏳ Фаза 3: Разделить analytics_queries.sql на отдельные VIEW
- ⏳ Фаза 4: Создать pyproject.toml

### Важно:
После выполнения этого скрипта необходимо:
1. Запустить скрипт обновления импортов
2. Протестировать пайплайн
3. Закоммитить изменения
"""
    
    readme_path = PROJECT_ROOT / "REFACTORING_STATUS.md"
    readme_path.write_text(readme_content, encoding="utf-8")
    print(f"  ✅ REFACTORING_STATUS.md создан")

def main():
    """Главная функция рефакторинга."""
    print("=" * 70)
    print("🚀 РЕФАКТОРИНГ СТРУКТУРЫ ПРОЕКТА - ФАЗА 1")
    print("=" * 70)
    
    try:
        create_directories()
        move_ml_modules()
        move_sql_files()
        consolidate_scripts()
        rename_files()
        create_readme()
        
        print("\n" + "=" * 70)
        print("✅ ФАЗА 1 ЗАВЕРШЕНА УСПЕШНО!")
        print("=" * 70)
        print("\nСледующие шаги:")
        print("1. Проверьте изменения: git status")
        print("2. Запустите: python update_imports.py")
        print("3. Протестируйте: python scripts/run_pipeline.py")
        
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
