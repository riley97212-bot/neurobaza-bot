import os
import json
import random
import requests
from groq import Groq

CHANNEL_ID = "@neurobaza_ai_news"
TG_TOKEN = os.environ.get("TG_TOKEN", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
HISTORY_FILE = "posted.json"

TOPICS = [
    "Полезный лайфхак или скрытая функция в современных нейросетях, которая экономит время в работе или учёбе",
    "Обзор полезной нейросети для генерации картинок, видео, звука или презентаций (название и как применять)",
    "Готовый мощный промпт (запрос) для нейросети на каждый день с примером использования",
    "Важный тренд в мире искусственного интеллекта: как ИИ-агенты и нейросети меняют профессии и бизнес",
    "Сравнение подходов к работе с нейросетями: как получать точные ответы с первого раза",
    "Необычный способ использования нейросетей в быту: планирование бюджета, изучение языков, рецепты или спорт",
    "Разбор частой ошибки при общении с ИИ и как её исправить"
]

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-100:], f, ensure_ascii=False, indent=2)

def get_working_model(client):
    models = client.models.list().data
    text_models = [
        m.id for m in models 
        if "whisper" not in m.id.lower() and "guard" not in m.id.lower() and "tts" not in m.id.lower()
    ]
    for preferred in ["70b", "llama", "qwen", "gemma", "mixtral"]:
        for m_id in text_models:
            if preferred in m_id.lower():
                return m_id
    return text_models[0]

def generate_post(topic, recent_titles):
    client = Groq(api_key=GROQ_API_KEY)
    model_name = get_working_model(client)
    print("Использую модель: " + model_name)
    
    avoid_text = "\n".join(recent_titles[-15:]) if recent_titles else "Пока постов не было"
    
    prompt = f"""
    Ты — главный редактор популярного Telegram-канала «НейроБаза | ИИ новости».
    Напиши уникальный, практичный и увлекательный пост для подписчиков на тему:
    «{topic}»

    НЕ повторяй темы и заголовки этих недавних постов:
    {avoid_text}

    Правила оформления:
    1. Сделай цепляющий заголовок с 1 подходящим эмодзи в начале (выдели жирным через <b>заголовок</b>).
    2. Пиши живым, простым языком («на пальцах»), без воды и канцелярита. Разбей текст на 3–4 коротких абзаца или удобный список.
    3. Дай реальную пользу: конкретный инструмент, совет или пример промпта (выдели промпт тегом <code>текст промпта</code>).
    4. Используй ТОЛЬКО HTML-теги <b></b>, <i></i> и <code></code>. Категорически запрещено использовать Markdown (** или #).
    5. Длина поста: 600–950 символов. В конце не добавляй хэштеги и ссылки.
    """
    
    chat_completion = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model=model_name,
        temperature=0.85,
    )
    return chat_completion.choices[0].message.content.strip()

def send_to_telegram(text):
    print("Длина токена TG_TOKEN:", len(TG_TOKEN))
    print("Есть ли двоеточие в токене:", ":" in TG_TOKEN)
    print("Начинается ли токен с http или @:", TG_TOKEN.startswith(("http", "@", "/")))
    
    host = "api.telegram.org"
    path = f"/bot{TG_TOKEN}/sendMessage"
    url = f"https://{host}{path}"
    
    payload = {
        "chat_id": CHANNEL_ID,
        "text": text,
        "parse_mode": "HTML"
    }
    response = requests.post(url, json=payload, timeout=20)
    if not response.ok:
        print("Ошибка Telegram API: " + response.text)
    response.raise_for_status()

def main():
    history = load_history()
    topic = random.choice(TOPICS)
    print("Выбрана рубрика: " + topic)
    
    post_text = generate_post(topic, history)
    first_line = post_text.split("\n")[0]
    print("Сгенерирован пост: " + first_line)
    
    send_to_telegram(post_text)
    history.append(first_line)
    save_history(history)
    print("УСПЕХ! Пост опубликован в Telegram!")

if __name__ == "__main__":
    main()
