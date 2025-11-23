"""
Скрипт для сравнения моделей на реальных данных из logs/1.log
Тестирует: qwen2.5:7b, gemma2:9b, llama3.1:8b

Согласно JRVS-002 и docs/PHILOSOPHY.md:
- Модель должна генерировать HTML сразу (не Markdown)
- Модель должна следовать структуре "• ЧТО: / • КАК:"
- Модель не должна добавлять вступления "Законспектируем"
"""
import asyncio
import sys
from pathlib import Path

# Добавляем корень проекта в путь
root_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(root_dir))

# Теперь импортируем как из установленного пакета
from telegram_analyzer.src.ai_summarizer import AISummarizer

# Тестовые данные (из logs/1.log)
TEST_CASES = [
    {
        "name": "@tests_promblem (технический пост с HTML)",
        "channel": "@tests_promblem",
        "messages": [
            {
                "text": """🎯 Новая функция: автоанализ каналов

Друзья, важные обновления!

Добавили долгожданную функцию автоматического анализа с поддержкой всех видов форматирования:

1. Жирный текст: Важно! Проверьте настройки перед запуском
2. Курсив: Например, для тестирования используйте команду /test
3. Подчёркнутый: Обязательно прочитайте документацию
4. Зачёркнутый: Старая цена 1000₽ → Новая цена 500₽
5. Код: Запустите npm install для установки зависимостей

Подробнее в посте: https://t.me/no_major_problem/81""",
                "views": 1,
                "entities": [
                    {"type": "bold", "offset": 3, "length": 33},
                    {"type": "text_link", "offset": 705, "length": 12, "url": "https://t.me/no_major_problem/81"}
                ]
            }
        ],
        "expected": {
            "has_html": True,
            "has_markdown": False,
            "has_structure": True,
            "has_links": True
        }
    },
    {
        "name": "@flashnnews (короткие бесполезные фразы)",
        "channel": "@flashnnews",
        "messages": [
            {"text": "Эт люди", "views": 0, "entities": []},
            {"text": "Бро", "views": 0, "entities": []},
            {"text": "ХАХАХАХАХА", "views": 0, "entities": []}
        ],
        "expected": {
            "is_skip": True  # Должна вернуть точку "."
        }
    },
    {
        "name": "@odevan (личные сообщения)",
        "channel": "@odevan",
        "messages": [
            {"text": "На чёрном просто всё видно (", "views": 34, "entities": []},
            {"text": "Сходили на квест называется", "views": 34, "entities": []}
        ],
        "expected": {
            "is_skip": True  # Личное без пользы → должна пропустить
        }
    },
    {
        "name": "@daniltunenski19057 (событие - полезное)",
        "channel": "@daniltunenski19057",
        "messages": [
            {
                "text": """Сегодня значимая дата – нашей Молодой Гвардии исполняется 20 лет!
Молодая Гвардия  — это в первую очередь люди, которые всегда готовы прийти на помощь. Будь то помощь в проведении мероприятий, гуманитарные миссии, помощь ветеранам Великой Отечественной войны и ветеранам СВО, помощь животным и многое другое.
   Свой личный путь в Молодой Гвардии я начал в августе 2024 года. За такой небольшой промежуток времени два раза побывал на гуманитарной миссии, участвовал в различных мероприятиях.""",
                "views": 3,
                "entities": [
                    {"type": "hashtag", "offset": 968, "length": 13},
                    {"type": "hashtag", "offset": 982, "length": 5}
                ]
            }
        ],
        "expected": {
            "has_html": False,  # Может не использовать форматирование
            "has_markdown": False,
            "has_structure": True,  # • ЧТО: / • КАК:
            "is_skip": False  # НЕ должна пропустить (полезное)
        }
    }
]


async def test_model(model_name: str):
    """Тестирование одной модели на всех тест-кейсах"""
    print(f"\n{'='*70}")
    print(f"🤖 Тестирование модели: {model_name}")
    print(f"{'='*70}\n")
    
    try:
        summarizer = AISummarizer(model=model_name)
    except Exception as e:
        print(f"❌ Ошибка инициализации модели {model_name}: {e}")
        return {"model": model_name, "error": str(e), "score": 0}
    
    results = []
    total_score = 0
    max_score = 0
    
    for i, case in enumerate(TEST_CASES, 1):
        print(f"\n📍 Тест {i}/4: {case['name']}")
        print(f"   Канал: {case['channel']}")
        print(f"   Сообщений: {len(case['messages'])}")
        
        try:
            summary = await summarizer.summarize_channel(case['channel'], case['messages'])
            
            # Анализ результата
            has_markdown = any(x in summary for x in ["###", "**", "__", "```"])
            has_html = any(x in summary for x in ["<b>", "<i>", "<u>", "<a href"])
            has_structure = "• ЧТО:" in summary
            is_skip = summary.strip() in [".", "..", "..."]
            has_links = "<a href=" in summary
            
            # Укорачиваем для вывода
            summary_preview = summary[:200] + "..." if len(summary) > 200 else summary
            
            print(f"\n   📄 Результат:")
            print(f"   {summary_preview}")
            print(f"\n   📊 Оценка:")
            
            # Подсчёт score для этого кейса
            case_score = 0
            case_max = 0
            expected = case["expected"]
            
            # Проверка HTML (40 баллов)
            if "has_html" in expected:
                case_max += 40
                if has_html == expected["has_html"]:
                    print(f"   ✅ HTML теги: {has_html}")
                    case_score += 40
                else:
                    print(f"   ❌ HTML теги: {has_html} (ожидалось {expected['has_html']})")
            
            # Проверка отсутствия Markdown (30 баллов)
            if "has_markdown" in expected:
                case_max += 30
                if has_markdown == expected["has_markdown"]:
                    print(f"   ✅ Нет Markdown: {not has_markdown}")
                    case_score += 30
                else:
                    print(f"   ❌ Есть Markdown: {has_markdown}")
            
            # Проверка структуры (20 баллов)
            if "has_structure" in expected:
                case_max += 20
                if has_structure == expected["has_structure"]:
                    print(f"   ✅ Структура (• ЧТО:): {has_structure}")
                    case_score += 20
                else:
                    print(f"   ❌ Структура (• ЧТО:): {has_structure} (ожидалось {expected['has_structure']})")
            
            # Проверка пропуска (50 баллов для skip-кейсов)
            if "is_skip" in expected:
                case_max += 50
                if is_skip == expected["is_skip"]:
                    print(f"   ✅ Пропуск (.): {is_skip}")
                    case_score += 50
                else:
                    print(f"   ❌ Пропуск (.): {is_skip} (ожидалось {expected['is_skip']})")
            
            # Проверка ссылок (10 баллов)
            if "has_links" in expected:
                case_max += 10
                if has_links == expected["has_links"]:
                    print(f"   ✅ Ссылки: {has_links}")
                    case_score += 10
                else:
                    print(f"   ❌ Ссылки: {has_links} (ожидалось {expected['has_links']})")
            
            case_percentage = (case_score / case_max * 100) if case_max > 0 else 0
            print(f"\n   🎯 Оценка за тест: {case_score}/{case_max} ({case_percentage:.1f}%)")
            
            total_score += case_score
            max_score += case_max
            
            results.append({
                "test": case['name'],
                "summary": summary_preview,
                "score": case_score,
                "max": case_max,
                "percentage": case_percentage
            })
            
        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
            results.append({
                "test": case['name'],
                "error": str(e),
                "score": 0,
                "max": 100
            })
    
    # Итоговая оценка
    final_percentage = (total_score / max_score * 100) if max_score > 0 else 0
    
    print(f"\n{'='*70}")
    print(f"📊 ИТОГОВАЯ ОЦЕНКА для {model_name}")
    print(f"{'='*70}")
    print(f"Баллы: {total_score}/{max_score}")
    print(f"Процент: {final_percentage:.1f}%")
    
    if final_percentage >= 90:
        verdict = "🏆 ОТЛИЧНО - рекомендуется к использованию"
    elif final_percentage >= 75:
        verdict = "✅ ХОРОШО - можно использовать"
    elif final_percentage >= 60:
        verdict = "⚠️ УДОВЛЕТВОРИТЕЛЬНО - требуются улучшения"
    else:
        verdict = "❌ ПЛОХО - не рекомендуется"
    
    print(f"Вердикт: {verdict}")
    print(f"{'='*70}\n")
    
    return {
        "model": model_name,
        "score": total_score,
        "max": max_score,
        "percentage": final_percentage,
        "verdict": verdict,
        "results": results
    }


async def main():
    """Главная функция - сравнение всех моделей"""
    print("=" * 70)
    print("🧪 СРАВНЕНИЕ МОДЕЛЕЙ ДЛЯ JRVS-002")
    print("=" * 70)
    print("\nСогласно docs/PHILOSOPHY.md:")
    print("• Модель должна генерировать HTML (не Markdown)")
    print("• Модель должна следовать структуре '• ЧТО: / • КАК:'")
    print("• Модель должна правильно фильтровать полезное/бесполезное")
    print("\nТестируем модели на 4 реальных кейсах из logs/1.log\n")
    
    models = ["qwen2.5:7b", "gemma2:9b", "llama3.1:8b"]
    all_results = []
    
    for model in models:
        try:
            result = await test_model(model)
            all_results.append(result)
        except KeyboardInterrupt:
            print("\n⚠️ Тестирование прервано пользователем")
            break
        except Exception as e:
            print(f"\n❌ Критическая ошибка при тестировании {model}: {e}")
            all_results.append({
                "model": model,
                "error": str(e),
                "score": 0,
                "max": 100,
                "percentage": 0,
                "verdict": "❌ ОШИБКА"
            })
    
    # Итоговая сравнительная таблица
    print("\n" + "=" * 70)
    print("📊 СРАВНИТЕЛЬНАЯ ТАБЛИЦА")
    print("=" * 70)
    print(f"{'Модель':<20} {'Баллы':<15} {'Процент':<15} {'Вердикт':<20}")
    print("-" * 70)
    
    for result in all_results:
        if "error" in result and result["score"] == 0:
            print(f"{result['model']:<20} {'Ошибка':<15} {'0.0%':<15} {result['verdict']:<20}")
        else:
            print(f"{result['model']:<20} {result['score']}/{result['max']:<10} {result['percentage']:.1f}%{'':<10} {result['verdict']:<20}")
    
    print("=" * 70)
    
    # Рекомендация
    best = max(all_results, key=lambda x: x.get("percentage", 0))
    
    if best["percentage"] >= 85:
        print(f"\n🏆 РЕКОМЕНДАЦИЯ: Использовать модель {best['model']}")
        print(f"   Причина: {best['percentage']:.1f}% точности (> 85%)")
        print(f"\n📝 Следующий шаг:")
        print(f"   1. Обновить ai_summarizer.py:")
        print(f"      def __init__(self, model: str = '{best['model']}'):")
        print(f"   2. Запустить бота и проверить на реальных данных")
    else:
        print(f"\n⚠️ ВНИМАНИЕ: Лучшая модель {best['model']} показала только {best['percentage']:.1f}%")
        print(f"   Рекомендация: Улучшить SYSTEM_PROMPT перед сменой модели")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️ Тестирование прервано")
