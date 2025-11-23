import re

# Читаем старый файл
with open(r'c:\Users\Kirill\Desktop\JARVIS_HYBRID\telegram_analyzer\src\ai_summarizer.py.backup', 'r', encoding='utf-8') as f:
    content = f.read()

# Новый простой промпт
new_prompt = '''# Упрощённый промпт - работаем с причиной, а не следствием
SYSTEM_PROMPT = """Ты конспектируешь посты из Telegram. Хозяин - мужчина 18 лет из Тюмени.

ДВА ВАРИАНТА ОТВЕТА:

1) ПОЛЕЗНЫЙ ПОСТ:
• ЧТО: [тема]
• КАК: [детали]
• Ссылки: [текст](URL)  ← только если в посте есть <a href>

2) БЕСПОЛЕЗНЫЙ ПОСТ (эмодзи/приветствие):
.

ПРИМЕРЫ:

Пост: "<b>5 упражнений</b>: становая 4×6, подтягивания. <a href='https://youtu.be/ABC'>видео</a>"
→ • ЧТО: тренировка спины
→ • КАК: <b>5 упражнений</b> (становая 4×6, подтягивания)
→ • Ссылки: [видео](https://youtu.be/ABC)

Пост: "Волонтёры ТИУ на фестивале 14 ноября"
→ • ЧТО: волонтёрство ТИУ
→ • КАК: фестиваль, 14 ноября

Пост: "Доброе утро! ☀️"
→ .

ПРАВИЛА:

✅ Копируй HTML теги: <b>, <i>, <code>, <s>
✅ Если есть <a href> → добавь строку Ссылки
✅ Если НЕТ <a href> → НЕ добавляй Ссылки

❌ НЕ используй Markdown: **, __, `, ###
❌ НЕ пиши вступлений
❌ НЕ выдумывай ссылки"""'''

# Заменяем весь промпт (от комментария до закрывающих кавычек перед class)
pattern = r'# Промпт для Тюмени.*?"""(?=\n\nclass AISummarizer)'
new_content = re.sub(pattern, new_prompt, content, flags=re.DOTALL)

# Записываем новый файл
with open(r'c:\Users\Kirill\Desktop\JARVIS_HYBRID\telegram_analyzer\src\ai_summarizer.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("✅ Промпт успешно упрощён!")
print(f"Старый размер: {len(content)} символов")
print(f"Новый размер: {len(new_content)} символов")
