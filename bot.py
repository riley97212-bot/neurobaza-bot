import os
import json
import datetime
import requests
from groq import Groq

CHANNEL_ID = "@neurobaza_ai_news"
TG_TOKEN = os.environ["TG_TOKEN"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]
HISTORY_FILE = "posted.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-500:], f, ensure_ascii=False, indent=2)

def rewrite_post(name, description, topics):
    client = Groq(api_key=GROQ_API_KEY)
    prompt = f"""
    Ты — автор популярного Telegram-канала «НейроБаза | ИИ новости».
    Напиши интересный, живой и понятный пост для Telegram на русском языке про новый ИИ-проект или нейросеть.
    
    Правила:
    1. Сделай цепляющий заголовок на русском языке с 1 подходящим эмодзи в начале (выдели жирным через <b>заголовок</b>).
    2. Простым языком («на пальцах», без сложных терминов для программистов) объясни в 2–3 коротких абзацах, что это за инструмент и что он умеет делать.
    3. Добавь 1 абзац с выводом: кому и как это может пригодиться в жизни или работе.
    4. Используй только HTML-теги <b></b> и <i></i>. Не используй символы ** или #.
    5. Длина поста: 500–850 символов. Без хэштегов и ссылок в конце.

    Название проекта: {name}
    Описание: {description}
    Теги: {topics}
    """
    
    chat_completion = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="llama-3.3-70b-versatile",
        temperature=0.7,
    )
    return chat_completion.choices[0].message.content.strip()

def send_to_telegram(text):
    url = f"https://telegram.org{TG_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHANNEL_ID,
        "text": text,
        "parse_mode": "HTML"
    }
    response = requests.post(url, json=payload, timeout=15)
    if not response.ok:
        print(f"Ошибка Telegram API: {response.text}")
    response.raise_for_status()

def main():
    history = load_history()
    print(f"Загружено из истории: {len(history)} записей")
    
    # Ищем самые популярные новые ИИ-проекты за последние 7 дней через внутренний API GitHub
    week_ago = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    url = f"https://github.com:>{week_ago}&sort=stars&order=desc&per_page=30"
    
    print("Запрашиваю свежие ИИ-проекты...")
    resp = requests.get(url, headers={"Accept": "application/vnd.github.v3+json"}, timeout=15)
    print(f"Статус ответа: {resp.status_code}")
    data = resp.json()
    items = data.get("items", [])
    print(f"Найдено проектов: {len(items)}")

    for item in items:
        repo_id = str(item.get("id", ""))
        name = item.get("name", "")
        desc = item.get("description") or ""
        topics = ", ".join(item.get("topics", []))
        
        if not repo_id or not desc or repo_id in history:
            continue
            
        print(f"Беру в работу: {name} — {desc}")
        try:
            post_text = rewrite_post(name, desc, topics)
            send_to_telegram(post_text)
            history.append(repo_id)
            save_history(history)
            print("УСПЕХ! Пост опубликован в канал!")
            return
        except Exception as e:
            print(f"Ошибка при обработке или отправке: {e}")

    print("Подходящих проектов пока не найдено.")

if __name__ == "__main__":
    main()
