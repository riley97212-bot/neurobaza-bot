import os
import json
import requests
from groq import Groq

CHANNEL_ID = "@neurobaza_ai_news"
TG_TOKEN = os.environ["TG_TOKEN"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]
HISTORY_FILE = "posted.json"

# Надёжные источники, которые никогда не блокируют серверы GitHub (Hacker News + Reddit AI)
SOURCES = [
    "https://algolia.com",
    "https://algolia.com",
    "https://algolia.com"
]

HEADERS = {
    "User-Agent": "NeuroBazaBot/1.0"
}

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-500:], f, ensure_ascii=False, indent=2)

def rewrite_post(title, url_source):
    client = Groq(api_key=GROQ_API_KEY)
    prompt = f"""
    Ты — автор популярного Telegram-канала «НейроБаза | ИИ новости».
    На основе этого заголовка свежей новости из мира технологий и ИИ напиши интересный, живой и понятный пост для Telegram на русском языке.
    
    Правила:
    1. Сделай цепляющий заголовок на русском языке с 1 подходящим эмодзи в начале (выдели жирным через <b>заголовок</b>).
    2. Раскрой суть темы простым языком («на пальцах») в 2–3 коротких абзацах, объясни контекст для обычного читателя.
    3. Добавь 1 абзац с выводом: почему это важно для индустрии или как это пригодится людям.
    4. Используй только HTML-теги <b></b> и <i></i>. Не используй символы ** или #.
    5. Длина поста: 500–850 символов. Без хэштегов и ссылок в конце.

    Исходный заголовок новости: {title}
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
    response = requests.post(url, json=payload)
    if not response.ok:
        print(f"Ошибка Telegram API: {response.text}")
    response.raise_for_status()

def main():
    history = load_history()
    print(f"Загружено из истории: {len(history)} записей")
    
    for api_url in SOURCES:
        print(f"Запрашиваю новости из API...")
        try:
            resp = requests.get(api_url, headers=HEADERS, timeout=15)
            data = resp.json()
            hits = data.get("hits", [])
            print(f"Получено новостей: {len(hits)}")
        except Exception as e:
            print(f"Ошибка загрузки: {e}")
            continue

        for item in hits:
            story_id = str(item.get("objectID", ""))
            title = item.get("title", "")
            story_url = item.get("url", "")
            
            if not story_id or not title or story_id in history:
                continue
                
            print(f"Беру в работу: {title}")
            try:
                post_text = rewrite_post(title, story_url)
                send_to_telegram(post_text)
                history.append(story_id)
                save_history(history)
                print("УСПЕХ! Пост опубликован в канал!")
                return
            except Exception as e:
                print(f"Ошибка при обработке или отправке: {e}")

    print("Свежих новостей пока не найдено.")

if __name__ == "__main__":
    main()
