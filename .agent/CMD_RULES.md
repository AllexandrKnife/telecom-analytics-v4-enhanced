# Инструкции по выполнению команд для агента

Эти правила описывают, как выполнять системные команды, обращаясь к локальному Python-скрипту `run_command.py`. Это позволяет обходить ограничения MCP на выполнение shell-команд.

## Формат инструкций

### 1. Выполнение команд через Python wrapper

Вместо `run_command(CommandLine="git status")` используй `run_command` с вызовом скрипта-обертки:

```
python C:\Users\dkolchin\scripts\run_command.py <твоя_команда>
```

**Примеры:**

```bash
# Git команды
python C:\Users\dkolchin\scripts\run_command.py git status
python C:\Users\dkolchin\scripts\run_command.py git add .
python C:\Users\dkolchin\scripts\run_command.py git commit -m "feat: message"

# DuckDB команды
python C:\Users\dkolchin\scripts\run_command.py duckdb telecom_analytics.duckdb
python C:\Users\dkolchin\scripts\run_command.py duckdb output/v2/analysis.duckdb -c "SELECT COUNT(*) FROM raw_data"

# Python скрипты
python C:\Users\dkolchin\scripts\run_command.py python test_margin_performance.py
```

### 2. Прямые инструкции

Если контекст потерян, следуй прямым указаниям:

```
@agent выполни следующее:
1. Перейди в директорию <DIR>
2. Инициализируй git репозиторий
...
```

## Этапы портирования (Пример)

Для выполнения "Этапа 0" миграции:
1. `python C:\Users\dkolchin\scripts\run_command.py git checkout -b feature/sql-migration`
2. `python C:\Users\dkolchin\scripts\run_command.py git add .`
3. `python C:\Users\dkolchin\scripts\run_command.py git commit -m "checkpoint: before v3 to v4 migration"`
