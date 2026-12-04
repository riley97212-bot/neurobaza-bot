import os
import json
import random
import urllib.parse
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

def generate_post_and_image_prompt(topic, recent_titles):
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

    Правила оформления поста:
    1. Сделай цепляющий заголовок с 1 подходящим эмодзи в начале (выдели жирным через <b>заголовок</b>).
    2. Пиши живым, простым языком («на пальцах»), без воды и канцелярита. Разбей текст на 3 коротких абзаца.
    3. Дай реальную пользу: конкретный инструмент, совет или пример промпта (выдели промпт тегом <code>текст промпта</code>).
    4. Используй ТОЛЬКО HTML-теги <b></b>, <i></i> и <code></code>. Запрещено использовать Markdown (** или #).
    5. ВАЖНО: Длина всего текста поста должна быть строго 550–800 символов (чтобы поместиться в подпись к картинке в Telegram). Без хэштегов и ссылок в конце.
    6. В самом конце с новой строки добавь разделитель ===IMAGE=== и напиши короткий промпт на АНГЛИЙСКОМ языке (8–12 слов) для генерации красивой, стильной, футуристичной иллюстрации к этому посту (например: futuristic neon brain glowing with data streams, digital art, 4k).
    """
    
    chat_completion = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model=model_name,
        temperature=0.85,
    )
    full_response = chat_completion.choices[0].message.content.strip()
    
    if "===IMAGE===" in full_response:
        parts = full_response.split("===IMAGE===")
        post_text = parts[0].strip()
        image_prompt = parts[1].strip().replace("\n", " ")
    else:
        post_text = full_response
        image_prompt = "futuristic artificial intelligence glowing neon technology abstract digital art"
        
    return post_text, image_prompt

def download_image(image_prompt):
    encoded_prompt = urllib.parse.quote(image_prompt)
    seed = random.randint(1, 999999)
    image_url = f"https://pollinations.ai{encoded_prompt}?width=1024&height=1024&seed={seed}&nologo=true"
    print("Генерирую картинку по запросу: " + image_prompt)
    
    resp = requests.get(image_url, timeout=45)
    if resp.ok and len(resp.content) > 5000:
        with open("post_image.jpg", "wb") as f:
            f.write(resp.content)
        return True
    return False

def send_to_telegram(text, has_image):
    host = "api.telegram.org"
    
    # Если есть картинка и текст не длиннее 1000 символов — отправляем фото с подписью
    if has_image and len(text) <= 1000:
        url = f"https://{host}/bot{TG_TOKEN}/sendPhoto"
        with open("post_image.jpg", "rb") as photo:
            response = requests.post(
                url,
                data={"chat_id": CHANNEL_ID, "caption": text, "parse_mode": "HTML"},
                files={"photo": photo},
                timeout=30
            )
        if response.ok:
            return
        print("Не удалось отправить фото, пробую текстом: " + response.text)

    # Запасной вариант: отправка только текстом
    url = f"https://{host}/bot{TG_TOKEN}/sendMessage"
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
    
    post_text, image_prompt = generate_post_and_image_prompt(topic, history)
    first_line = post_text.split("\n")[0]
    print("Сгенерирован пост: " + first_line)
    
    has_image = False
    try:
        has_image = download_image(image_prompt)
        print("Картинка успешно создана:", has_image)
    except Exception as e:
        print("Ошибка генерации картинки (пост выйдет текстом):", e)
    
    send_to_telegram(post_text, has_image)
    
    # Удаляем временный файл картинки, чтобы не засорять репозиторий
    if os.path.exists("post_image.jpg"):
        os.remove("post_image.jpg")
        
    history.append(first_line)
    save_history(history)
    print("УСПЕХ! Пост с картинкой опубликован в Telegram!")

if __name__ == "__main__":
    main()
