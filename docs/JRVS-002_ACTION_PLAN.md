# JRVS-002: План устранения проблемы с Markdown

**Дата:** 17 ноября 2025  
**Приоритет:** 🔴 CRITICAL  
**Статус:** IN PROGRESS

---

## 🎯 Проблема

Модель qwen2.5:7b генерирует Markdown (`###`, `**`) вместо HTML, что делает выжимки нечитаемыми в Telegram.

**Из логов:**
```
Model response: "### Законспектируем пост:\n\n**Название функции:**..."
❌ МОДЕЛЬ НАРУШИЛА ИНСТРУКЦИИ! Найден Markdown
```

---

## ✅ Решение

### Стратегия: Смена модели + упрощение промпта

❌ **НЕ делаем:** Постобработку Markdown→HTML (ненадёжно)  
✅ **Делаем:** Используем более умную модель, которая следует инструкциям

---

## 📋 Чек-лист выполнения

### Фаза 1: Установка моделей (10-15 мин)
```powershell
# Проверяем что установлено
ollama list

# Устанавливаем кандидатов
ollama pull gemma2:9b    # Рекомендуется (Google)
ollama pull llama3.1:8b  # Альтернатива (Meta)
```

**Ожидаемый результат:**
```
NAME               ID           SIZE    MODIFIED
qwen2.5:7b         abc123       4.7 GB  1 day ago
gemma2:9b          def456       5.5 GB  1 minute ago
llama3.1:8b        ghi789       4.7 GB  2 minutes ago
```

---

### Фаза 2: Тестирование моделей (30-40 мин)

**2.1. Создать тестовый скрипт:**

`telegram_analyzer/tests/test_model_comparison.py`:
```python
import asyncio
from pathlib import Path
import sys

# Добавляем путь к модулям
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ai_summarizer import AISummarizer

# Тестовые данные (из logs/1.log)
test_data = {
    "@tests_promblem": [
        {
            "text": "🎯 Новая функция: автоанализ каналов\n\nДрузья, важные обновления!...",
            "views": 1,
            "entities": [
                {"type": "bold", "offset": 3, "length": 33},
                {"type": "text_link", "offset": 705, "length": 12, "url": "https://t.me/no_major_problem/81"}
            ]
        }
    ],
    "@flashnnews": [
        {"text": "Эт люди", "views": 0, "entities": []},
        {"text": "Бро", "views": 0, "entities": []},
        {"text": "ХАХАХАХАХА", "views": 0, "entities": []}
    ]
}

async def test_model(model_name: str):
    print(f"\n{'='*60}")
    print(f"Тестирование модели: {model_name}")
    print(f"{'='*60}\n")
    
    summarizer = AISummarizer(model=model_name)
    
    for channel, messages in test_data.items():
        print(f"\n📍 Канал: {channel}")
        summary = await summarizer.summarize_channel(channel, messages)
        
        # Анализ результата
        has_markdown = any(x in summary for x in ["###", "**", "__", "```"])
        has_html = any(x in summary for x in ["<b>", "<i>", "<a href"])
        has_structure = "• ЧТО:" in summary
        is_skip = summary.strip() in [".", "..", "..."]
        
        print(f"  Результат: {summary[:150]}...")
        print(f"  ✓ HTML теги: {has_html}")
        print(f"  ✗ Markdown: {has_markdown}")
        print(f"  ✓ Структура (• ЧТО:): {has_structure}")
        print(f"  ✓ Пропуск (.): {is_skip}")
        
        # Оценка
        score = 0
        if has_html: score += 40
        if not has_markdown: score += 30
        if has_structure or is_skip: score += 30
        
        print(f"  📊 Оценка: {score}/100")

async def main():
    models = ["qwen2.5:7b", "gemma2:9b", "llama3.1:8b"]
    
    for model in models:
        try:
            await test_model(model)
        except Exception as e:
            print(f"❌ Ошибка при тестировании {model}: {e}")
    
    print(f"\n{'='*60}")
    print("Тестирование завершено!")
    print("Выберите модель с наибольшей оценкой для ЭТАПА 3")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    asyncio.run(main())
```

**2.2. Запустить тест:**
```powershell
cd telegram_analyzer
python tests/test_model_comparison.py
```

**2.3. Проанализировать результаты:**
- Смотрим оценки (score) для каждой модели
- Выбираем модель с score > 85

---

### Фаза 3: Обновление кода (15-20 мин)

**После выбора модели (например, gemma2:9b):**

**3.1. Обновить ai_summarizer.py:**

Найти строку:
```python
def __init__(self, model: str = "qwen2.5:7b"):
```

Заменить на:
```python
def __init__(self, model: str = "gemma2:9b"):
```

**3.2. Обновить документацию в README.md:**

Добавить в раздел "Требования":
```markdown
### AI модель

Установите Ollama и модель gemma2:9b:
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull gemma2:9b
```

Почему gemma2:9b?
- Лучше следует инструкциям форматирования
- Генерирует HTML теги вместо Markdown
- Меньше галлюцинаций
```

**3.3. Обновить .env.example:**
```env
# AI Configuration
AI_MODEL=gemma2:9b
```

---

### Фаза 4: Проверка (10 мин)

```powershell
# Запустить бота
cd JARVIS_PY
python main.py

# В Telegram боте:
# /summary "Личные тгк"
```

**Ожидаемый результат:**
- ✅ Выжимка содержит `<b>`, `<i>`, `<a href>`
- ❌ Нет `###`, `**`, `__`
- ✅ Структура: "• ЧТО: / • КАК:"

---

## 🎉 Критерии успеха

- [ ] Установлены gemma2:9b и llama3.1:8b
- [ ] Тестовый скрипт выполнен успешно
- [ ] Выбрана модель с score > 85
- [ ] Код обновлен на новую модель
- [ ] Документация обновлена
- [ ] Реальный тест в боте прошёл успешно
- [ ] HTML форматирование работает в 95%+ случаев

---

## 📝 Заметки

- Если gemma2:9b недоступна → использовать llama3.1:8b
- Если обе модели не работают → вернуться к qwen2.5:7b + добавить МИНИМАЛЬНУЮ постобработку (только удаление "###")
- После выбора модели → переходить к упрощению промпта (ШАГ 5 из TODO.md)

---

## 🔗 Связанные документы

- `docs/TODO.md` — полный план работ
- `logs/1.log` — логи с примерами проблемы
- `telegram_analyzer/src/ai_summarizer.py` — код для изменения
