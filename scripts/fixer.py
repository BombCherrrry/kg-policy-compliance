# =============================================================================
# fixer.py — Автоматический исправитель нарушений редакционной политики
# Версия 7.0 — написан под реальные данные predictions.csv
#
# Что исправляет:
#   1. «Ёлочки» и другие нестандартные кавычки → "прямые"
#   2. Голые ссылки (https://...) → [текст](https://...)
#   3. НЕ трогает уже правильные Markdown-ссылки [текст](URL)
# =============================================================================

import re       # регулярные выражения — основной инструмент
import os       # работа с путями к файлам
import pandas as pd  # чтение/запись CSV


# =============================================================================
# БЛОК 1: ИСПРАВЛЕНИЕ КАВЫЧЕК
# =============================================================================

# Все виды «неправильных» кавычек, которые встречаются в данных:
#   «»  — русские ёлочки (самые частые нарушения)
#   „"  — немецкие кавычки
#   ""  — «умные» английские (фигурные)
#   ''  — одинарные фигурные
BAD_QUOTES_PATTERN = re.compile(r'[«»„\u201c\u201d\u2018\u2019]')

def normalize_quotes(text: str) -> str:
    """
    Заменяет все нестандартные кавычки на прямые двойные "...".

    Примеры:
        «JOIN»            →  "JOIN"
        „overfitting"     →  "overfitting"
        'сообщение'       →  "сообщение"  (одинарные фигурные)

    НЕ трогает:
        'WHERE  — одинарная прямая апостроф (это отдельный вопрос, см. ниже)
        "уже правильные"  — уже прямые двойные (они не попадают в паттерн)
    """
    if not isinstance(text, str):
        return text  # если вдруг пришло NaN или None — возвращаем как есть

    return BAD_QUOTES_PATTERN.sub('"', text)


# =============================================================================
# БЛОК 2: ИСПРАВЛЕНИЕ ГОЛЫХ ССЫЛОК
# =============================================================================

def wrap_bare_urls(text: str) -> str:
    """
    Находит голые URL и оборачивает их в Markdown-формат [текст](URL).

    Обрабатываемые случаи (все из реальных данных):
      "здесь: https://..."        →  [здесь](https://...)
      "ссылке https://..."        →  [ссылке](https://...)
      "GitHub: https://github.com"→  [GitHub](https://github.com)
      "Tutorial (https://...)"    →  [Tutorial](https://...)  ← скобки!
      "NumPy (https://...)"       →  [NumPy](https://...)

    НЕ трогает:
      [текст](https://...)  — уже правильная Markdown-ссылка
    """
    if not isinstance(text, str):
        return text

    # --- ШАГ 1: Защищаем уже правильные MD-ссылки ---
    # Собираем список заглушек {ключ: оригинал}
    placeholders = {}

    def protect_md_link(m):
        key = f"__MDLINK{len(placeholders)}__"
        placeholders[key] = m.group(0)
        return key

    # [текст без скобок](https://что-угодно-без-закрывающей-скобки)
    protected = re.sub(r'\[[^\]]+\]\(https?://[^\)]+\)', protect_md_link, text)

    # --- ШАГ 2: Обрабатываем паттерн "слово (URL)" ---
    # Пример: "SQL Tutorial (https://www.sqlitetutorial.net/)"
    # → "SQL [Tutorial](https://www.sqlitetutorial.net/)"
    def replace_paren_url(m):
        anchor = m.group(1)   # слово перед скобкой
        url    = m.group(2)   # URL внутри скобок
        return f'[{anchor}]({url})'

    # Паттерн: слово + пробелы + ( + URL + )
    paren_pattern = re.compile(
        r'([\wа-яА-ЯёЁ][\wа-яА-ЯёЁ0-9_-]*)'  # слово (русское или латинское)
        r'\s*\('                                  # открывающая скобка
        r'(https?://[^\)\s]+)'                   # URL без ) и пробелов
        r'\)',                                    # закрывающая скобка
        re.UNICODE
    )
    protected = paren_pattern.sub(replace_paren_url, protected)

    # --- ШАГ 3: Обрабатываем паттерн "слово: URL" и "слово URL" ---
    # Пример: "здесь: https://..." → "[здесь](https://...)"
    # Пример: "ссылке https://..." → "[ссылке](https://...)"
    def replace_inline_url(m):
        anchor    = m.group(1)   # слово-якорь
        separator = m.group(2)   # разделитель (": " или " ")
        url       = m.group(3)   # голый URL

        # Если разделитель содержит ":", убираем его — он теперь не нужен
        # (ссылка сама несёт смысл)
        if ':' in separator:
            return f'[{anchor}]({url})'
        else:
            return f'[{anchor}]({url})'

    # Ищем: слово + (": " ИЛИ " ") + URL
    # Слово — последовательность букв/цифр/дефисов без пробелов
    inline_pattern = re.compile(
        r'([\wа-яА-ЯёЁ][\wа-яА-ЯёЁ0-9_-]*)'  # слово-якорь
        r'(:\s+|\s+)'                            # разделитель
        r'(https?://\S+)',                        # голый URL
        re.UNICODE
    )
    protected = inline_pattern.sub(replace_inline_url, protected)

    # --- ШАГ 4: Восстанавливаем защищённые MD-ссылки ---
    for key, original in placeholders.items():
        protected = protected.replace(key, original)

    return protected


# =============================================================================
# БЛОК 3: ГЛАВНАЯ ФУНКЦИЯ — применяем все исправления по очереди
# =============================================================================

def fix_text(text: str) -> str:
    """
    Применяет все исправления к одной строке текста.
    Порядок важен: сначала кавычки, потом ссылки.
    """
    if not isinstance(text, str):
        return text

    t = normalize_quotes(text)   # шаг 1: кавычки
    t = wrap_bare_urls(t)        # шаг 2: ссылки
    return t


# =============================================================================
# БЛОК 4: ТЕСТЫ — проверяем, что всё работает ДО запуска на реальных данных
# =============================================================================

def run_tests() -> bool:
    """
    Набор тест-кейсов из реальных строк predictions.csv.
    Возвращает True если все тесты прошли, иначе False.
    """
    test_cases = [
        # --- ТЕСТЫ НА КАВЫЧКИ ---
        (
            'Чтобы объединить две таблицы в SQL, используйте оператор «JOIN»',
            'Чтобы объединить две таблицы в SQL, используйте оператор "JOIN"',
            'ёлочки → прямые'
        ),
        (
            'Jupyter Notebook запускается командой «jupyter notebook»',
            'Jupyter Notebook запускается командой "jupyter notebook"',
            'ёлочки в команде'
        ),
        (
            'Для работы с базами данных в Python используйте библиотеку «sqlite3».',
            'Для работы с базами данных в Python используйте библиотеку "sqlite3".',
            'ёлочки с точкой в конце'
        ),

        # --- ТЕСТЫ НА ССЫЛКИ ---
        (
            'Подробную инструкцию по установке Python можно найти здесь: https://www.python.org/downloads/',
            'Подробную инструкцию по установке Python можно найти [здесь](https://www.python.org/downloads/)',
            'слово + двоеточие + URL'
        ),
        (
            'Официальная документация scikit-learn: https://scikit-learn.org/stable/user_guide.html',
            'Официальная документация [scikit-learn](https://scikit-learn.org/stable/user_guide.html)',
            'слово с дефисом + двоеточие + URL (двоеточие убирается)'
        ),
        (
            'Официальный сайт GitHub: https://github.com',
            'Официальный сайт [GitHub](https://github.com)',
            'слово + двоеточие + короткий URL (двоеточие убирается)'
        ),
        (
            'Документация по Kafka: https://kafka.apache.org/42/getting-started/introduction/',
            'Документация по [Kafka](https://kafka.apache.org/42/getting-started/introduction/)',
            'длинный URL'
        ),
        (
            'Чтобы скачать Python, перейдите по ссылке https://www.python.org/downloads/',
            'Чтобы скачать Python, перейдите по [ссылке](https://www.python.org/downloads/)',
            'URL через пробел — слово "ссылке" становится якорем'
        ),
        (
            'Лучший туториал по SQL можно найти здесь: SQL Tutorial (https://www.sqlitetutorial.net/)',
            'Лучший туториал по SQL можно найти здесь: SQL [Tutorial](https://www.sqlitetutorial.net/)',
            'URL в скобках'
        ),
        (
            'Для установки NumPy используйте команду pip - подробнее в документации NumPy (https://numpy.org/doc/)',
            'Для установки NumPy используйте команду pip - подробнее в документации [NumPy](https://numpy.org/doc/)',
            'URL в скобках после дефиса'
        ),

        # --- ТЕСТ: НЕ ТРОГАЕМ УЖЕ ПРАВИЛЬНЫЕ ССЫЛКИ ---
        (
            'Подробную инструкцию по установке Python можно найти [здесь](https://www.python.org/downloads/)',
            'Подробную инструкцию по установке Python можно найти [здесь](https://www.python.org/downloads/)',
            'уже корректная MD-ссылка — не трогаем!'
        ),
        (
            'Полное руководство по Scikit-learn доступно по адресу [Scikit-learn документация](https://scikit-learn.org/stable/)',
            'Полное руководство по Scikit-learn доступно по адресу [Scikit-learn документация](https://scikit-learn.org/stable/)',
            'уже корректная MD-ссылка с пробелом — не трогаем!'
        ),

        # --- ТЕСТ: ЧИСТЫЙ ТЕКСТ БЕЗ НАРУШЕНИЙ — не трогаем ---
        (
            'В SQL подзапросы пишутся внутри скобок',
            'В SQL подзапросы пишутся внутри скобок',
            'чистый текст без нарушений'
        ),
        (
            'В ML confusion matrix помогает оценить качество классификации',
            'В ML confusion matrix помогает оценить качество классификации',
            'технический текст без нарушений'
        ),
    ]

    print("=" * 60)
    print("SMOKE TESTS — проверка перед запуском на реальных данных")
    print("=" * 60)

    all_ok = True
    for inp, expected, description in test_cases:
        got = fix_text(inp)
        passed = (got == expected)
        status = "✅ OK " if passed else "❌ FAIL"
        print(f"\n{status}  [{description}]")
        if not passed:
            all_ok = False
            print(f"  Вход    : {inp}")
            print(f"  Ожидали : {expected}")
            print(f"  Получили: {got}")

    print("\n" + "=" * 60)
    if all_ok:
        print("✅ ВСЕ ТЕСТЫ ПРОШЛИ — запускаем фиксер на реальных данных")
    else:
        print("❌ ЕСТЬ ОШИБКИ — смотри вывод выше")
    print("=" * 60)

    return all_ok


# =============================================================================
# БЛОК 5: ОСНОВНАЯ ПРОГРАММА — запускается через `python scripts/fixer.py`
# =============================================================================

if __name__ == "__main__":

    # --- Запускаем тесты ---
    tests_passed = run_tests()

    if not tests_passed:
        print("\n⛔ Остановлено: тесты не прошли. Исправь ошибки выше.")
        exit(1)

    print()

    # --- Пути к файлам ---
    # Скрипт запускается из корня проекта: python scripts/fixer.py
    INPUT_FILE  = os.path.join('data', 'predictions.csv')   # исходный файл
    OUTPUT_FILE = os.path.join('data', 'predictions_fixed.csv')  # результат

    # --- Проверяем, что входной файл существует ---
    if not os.path.exists(INPUT_FILE):
        print(f"⛔ Файл не найден: {INPUT_FILE}")
        print("   Убедись, что запускаешь скрипт из папки KG_policy_project:")
        print("   cd KG_policy_project")
        print("   python scripts/fixer.py")
        exit(1)

    # --- Читаем данные ---
    print(f"📂 Читаем: {INPUT_FILE}")
    df = pd.read_csv(INPUT_FILE, encoding='utf-8')
    print(f"   Загружено строк: {len(df)}")

    # --- Применяем фиксер к каждой строке столбца text_out ---
    original_texts = df['text_out'].astype(str).copy()  # сохраняем оригиналы для сравнения
    df['text_out_fixed'] = original_texts.apply(fix_text)

    # --- Считаем статистику ---
    changed_mask = original_texts != df['text_out_fixed']
    changed_count = changed_mask.sum()

    # --- Сохраняем результат ---
    df.to_csv(OUTPUT_FILE, index=False, encoding='utf-8')
    print(f"\n✅ Готово! Сохранено в: {OUTPUT_FILE}")
    print(f"   Всего строк:     {len(df)}")
    print(f"   Исправлено:      {changed_count}")
    print(f"   Не изменялись:   {len(df) - changed_count}")

    # --- Показываем примеры исправлений ---
    print("\n" + "─" * 60)
    print("ПРИМЕРЫ ИСПРАВЛЕНИЙ (первые 15):")
    print("─" * 60)

    shown = 0
    for orig, fixed in zip(original_texts, df['text_out_fixed']):
        if orig != fixed and shown < 15:
            print(f"\n  БЫЛО : {orig}")
            print(f"  СТАЛО: {fixed}")
            shown += 1

    if shown == 0:
        print("  (нарушений не найдено — все тексты уже соответствуют политике)")

    print("\n🏁 Фиксер завершил работу.")
    print("   Следующий шаг: импортируй predictions_fixed.csv в DB Browser for SQLite")