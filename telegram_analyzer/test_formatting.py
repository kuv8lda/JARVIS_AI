"""
Тест форматирования entities в HTML
JRVS-008.2
"""
import sys
from pathlib import Path

# Добавляем путь к модулю
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from telegram_analyzer.src.text_formatter import entities_to_html


def test_formatting():
    """Тестирование различных типов форматирования"""
    
    # Тест 1: Жирный текст
    text1 = "Это жирный текст в середине"
    entities1 = [
        {'type': 'bold', 'offset': 4, 'length': 6}  # "жирный" = 6 символов
    ]
    result1 = entities_to_html(text1, entities1)
    print("Тест 1 (жирный):")
    print(f"  Вход: {text1}")
    print(f"  Выход: {result1}")
    print(f"  Ожидалось: Это <b>жирный</b> текст в середине")
    print()
    
    # Тест 2: Ссылка
    text2 = "Перейди по ссылке здесь"
    entities2 = [
        {'type': 'text_link', 'offset': 18, 'length': 5, 'url': 'https://example.com'}  # "здесь" начинается с 18
    ]
    result2 = entities_to_html(text2, entities2)
    print("Тест 2 (ссылка):")
    print(f"  Вход: {text2}")
    print(f"  Выход: {result2}")
    print(f"  Ожидалось: Перейди по ссылке <a href=\"https://example.com\">здесь</a>")
    print()
    
    # Тест 3: Несколько форматов
    text3 = "Жирный и курсив текст"
    entities3 = [
        {'type': 'bold', 'offset': 0, 'length': 6},    # "Жирный" = 6 символов
        {'type': 'italic', 'offset': 9, 'length': 6}   # "курсив" начинается с 9
    ]
    result3 = entities_to_html(text3, entities3)
    print("Тест 3 (несколько форматов):")
    print(f"  Вход: {text3}")
    print(f"  Выход: {result3}")
    print(f"  Ожидалось: <b>Жирный</b> и <i>курсив</i> текст")
    print()
    
    # Тест 4: Код
    text4 = "Используй команду print('Hello')"
    entities4 = [
        {'type': 'code', 'offset': 18, 'length': 14}  # "print('Hello')" = 14 символов, начинается с 18
    ]
    result4 = entities_to_html(text4, entities4)
    print("Тест 4 (код):")
    print(f"  Вход: {text4}")
    print(f"  Выход: {result4}")
    print(f"  Ожидалось: Используй команду <code>print('Hello')</code>")
    print()
    
    # Тест 5: URL
    text5 = "Посмотри https://example.com для деталей"
    entities5 = [
        {'type': 'url', 'offset': 9, 'length': 19}  # "https://example.com" = 19 символов, начинается с 9
    ]
    result5 = entities_to_html(text5, entities5)
    print("Тест 5 (URL):")
    print(f"  Вход: {text5}")
    print(f"  Выход: {result5}")
    print(f"  Ожидалось: Посмотри <a href=\"https://example.com\">https://example.com</a> для деталей")
    print()
    
    # Тест 6: Экранирование HTML
    text6 = "Код с <tag> символами"
    entities6 = [
        {'type': 'bold', 'offset': 6, 'length': 5}  # "<tag>" = 5 символов, начинается с 6
    ]
    result6 = entities_to_html(text6, entities6)
    print("Тест 6 (экранирование HTML):")
    print(f"  Вход: {text6}")
    print(f"  Выход: {result6}")
    print(f"  Ожидалось: Код с <b>&lt;tag&gt;</b> символами")
    print()


if __name__ == '__main__':
    print("=" * 60)
    print("ТЕСТИРОВАНИЕ ФОРМАТИРОВАНИЯ ENTITIES → HTML")
    print("=" * 60)
    print()
    
    test_formatting()
    
    print("=" * 60)
    print("ТЕСТЫ ЗАВЕРШЕНЫ")
    print("=" * 60)
