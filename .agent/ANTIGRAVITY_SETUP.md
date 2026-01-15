# Настройка Google Antigravity IDE для проекта PandasAI_Project_v4_SQL

## Расположение Rules и Skills

### Для Google Antigravity IDE

**Workspace-level (в проекте):**
```
.agent/
├── AGENTS.md (общие правила проекта)
├── rules/
│   ├── data-quality-rules.md (правила качества данных)
│   └── code-style-rules.md (правила стиля кода)
└── skills/
    ├── data-quality-audit/
    │   ├── SKILL.md (описание навыка)
    │   └── resources/
    │       ├── revenue-validation-checklist.md
    │       ├── cost-validation-checklist.md
    │       ├── duplicate-detection-procedure.md
    │       ├── phantom-channels-definition.md
    │       └── quality-thresholds.yaml
    └── code-review/
        ├── SKILL.md (описание навыка)
        └── resources/
            ├── python-style-guide.md
            ├── polars-best-practices.md
            └── error-handling-patterns.md
```

**Global-level (для всех проектов):**
```
~/.gemini/antigravity/
├── rules/
│   └── (глобальные правила)
└── skills/
    └── (глобальные навыки)
```

## Как использовать Rules

### Активация Rules

Rules в файле `.agent/rules/*.md` автоматически активируются при запуске Antigravity.

Когда вы даете задание агенту, он будет:
1. Читать AGENTS.md для общих правил
2. Применять правила из `rules/data-quality-rules.md`
3. Применять правила из `rules/code-style-rules.md`
4. Следовать всем инструкциям

### Пример использования

**Вы говорите агенту:**
"Проверь качество данных в input/13_Россия_01_11_25.xlsx"

**Агент автоматически:**
1. Прочитает `data-quality-rules.md`
2. Проверит revenue (отрицательные, NULL, выбросы)
3. Проверит cost (отрицательные КРИТИЧНО, NULL, дубликаты)
4. Найдет дубликаты по правильному ключу
5. Найдет фантомные каналы
6. Логирует все с деталями
7. Создаст audit-отчет

## Как использовать Skills

### Активация Skills

Skills в папке `.agent/skills/` автоматически загружаются при запуске Antigravity.

Когда вы даете задание, агент:
1. Анализирует описание в SKILL.md
2. Если задание совпадает с описанием → загружает навык
3. Выполняет задачу по инструкциям из SKILL.md
4. Использует ресурсы из папки `resources/`

### Явный вызов Skills

Вы можете явно вызвать навык:

```
@data-quality-audit Проведи полный аудит качества данных
@code-review Проверь код в analysis_v2/core/calculations.py
```

### Автоматический вызов Skills

Агент автоматически вызывает навык когда:
- Вы просите "Проверь качество данных" → вызывает `@data-quality-audit`
- Вы просите "Проверь код" → вызывает `@code-review`
- Вы просите "Аудит данных" → вызывает `@data-quality-audit`

## Сравнение с Windsurf

| Аспект | Google Antigravity | Windsurf |
|--------|-------------------|----------|
| **Rules расположение** | `.agent/rules/` | `.windsurf/rules/` |
| **Skills расположение** | `.agent/skills/` | `.windsurf/skills/` |
| **Общие правила** | `AGENTS.md` в корне `.agent/` | `AGENTS.md` в корне проекта |
| **Активация Rules** | Автоматическая при запуске | Автоматическая по местоположению |
| **Вызов Skills** | `@skill-name` или автоматический | `/skill-name` или автоматический |
| **Формат SKILL.md** | YAML frontmatter + Markdown | YAML frontmatter + Markdown |

## Инициализация для нового проекта

Если вы хотите использовать эту конфигурацию в новом проекте:

1. Скопируйте папку `.agent/` в корень проекта
2. Отредактируйте `AGENTS.md` под ваш проект
3. Отредактируйте Rules под ваши требования
4. Отредактируйте Skills под ваши процессы
5. Запустите Antigravity

## Проверка что всё работает

Чтобы проверить что Rules и Skills работают:

1. Откройте Antigravity
2. Скажите агенту: "Какие правила и навыки доступны?"
3. Агент должен перечислить все Rules и Skills из `.agent/`
4. Попросите агента: "Проверь качество данных" (должен вызвать `@data-quality-audit`)
5. Попросите агента: "Проверь код" (должен вызвать `@code-review`)

## Обновление Rules и Skills

Когда вы обновляете Rules или Skills:

1. Отредактируйте файлы в `.agent/rules/` или `.agent/skills/`
2. Перезагрузите Antigravity (File → Reload Window)
3. Новые Rules и Skills будут загружены автоматически

## Документация

Для подробной информации смотрите:
- `GOOGLE_ANTIGRAVITY_GETTING_STARTED_RU.md` - полная документация Antigravity
- `AGENTS.md` - общие правила проекта
- `.agent/rules/*.md` - специфичные правила
- `.agent/skills/*/SKILL.md` - описание навыков
