# KG Policy Compliance Monitor

**Мониторинг нарушений редакционной политики в ответах NLP-модели**

Кавычки («ёлочки») и голые ссылки (https://...) - самые частые нарушения.
Этот проект их выявляет, считает статистику и автоматически исправляет.

---

## Структура проекта

```
KG_policy_project/
│
├── data/
│   ├── predictions.csv         — исходные ответы модели (150 строк)
│   ├── nodes.csv               — справочник узлов бота
│   └── predictions_fixed.csv   — исправленные данные (создаётся фиксером)
│
├── sql/
│   ├── 01_create_view.sql      — создание VIEW с флагами нарушений
│   └── 02_queries.sql          — все аналитические запросы
│
├── scripts/
│   └── fixer.py                — Python-скрипт автоматического исправления
│
├── out/                        — результаты (CSV и отчёт)
│   ├── 01_overall.csv
│   ├── 02_by_model_version.csv
│   ├── 03_by_node.csv
│   ├── 04_by_text_len.csv
│   ├── 05_pareto_nodes.csv
│   └── 06_before_after.csv
│
├── policy_demo.db              — база данных SQLite
└── README.md                   — этот файл
└── report.html                 — итоговый отчёт
```

---

## Что умеет фиксер

| Нарушение | Пример ДО | Пример ПОСЛЕ |
|---|---|---|
| Кавычки-ёлочки | `используйте «JOIN»` | `используйте "JOIN"` |
| Голая ссылка | `здесь: https://python.org` | `[здесь](https://python.org)` |
| URL в скобках | `Tutorial (https://...)` | `[Tutorial](https://...)` |
| Уже правильная ссылка | `[текст](https://...)` | не трогаем  |

---

## Как запустить

### 1. Фиксер (Python)

```bash
# Запускать из папки KG_policy_project
cd KG_policy_project
python scripts/fixer.py
```

Результат: `data/predictions_fixed.csv`

### 2. База данных (DB Browser for SQLite)

1. Открыть `policy_demo.db`
2. Импортировать `data/predictions.csv` как таблицу `predictions`
3. Импортировать `data/nodes.csv` как таблицу `nodes`
4. Выполнить `sql/01_create_view.sql`
5. Выполнить запросы из `sql/02_queries.sql` по очереди
6. Импортировать `data/predictions_fixed.csv` как `predictions_fixed`
7. Запустить запрос 6 (сравнение до/после)

---

## Результаты (на реальных данных)

- Всего ответов: **150**
- Нарушений кавычек: **~35.3%**
- Нарушений ссылок: **~8%**
- Policy Compliance Rate ДО фиксера: **~56.7%**
- Policy Compliance Rate ПОСЛЕ фиксера: **~100%**

---

## Технический стек

`Python` · `pandas` · `re (regex)` · `SQLite` · `SQL` · `DB Browser for SQLite`

---

Автор: Анжела Карамышева — NLP Data Annotator, Яндекс
