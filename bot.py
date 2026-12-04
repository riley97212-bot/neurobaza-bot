import os
import json
import feedparser
import requests
from groq import Groq

CHANNEL_ID = "@neurobaza_ai_news"
TG_TOKEN = os.environ["TG_TOKEN"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]
HISTORY_FILE = "posted.json"

RSS_FEEDS = [
    "https://habr.com",
    "https://3dnews.ru",
    "https://ixbt.com",
    "https://techcrunch.com",
    "https://theverge.com",
    "https://venturebeat.com"
]

AI_KEYWORDS = [
    "ии", "нейросет", "gpt", "ai", "openai", "claude", "gemini", 
    "llm", "midjourney", "sora", "deepseek", "искусственн", 
    "artificial intelligence", "machine learning", "chatgpt", "anthropic"
]

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-500:], f, ensure_ascii=False, indent=2)

def rewrite_post(title, summary):
    client = Groq(api_key=GROQ_API_KEY)
    prompt = f"""
    Ты — автор популярного Telegram-канала «НейроБаза | ИИ новости».
    Переведи (если новость на английском) и перепиши эту новость в интересный, живой и понятный пост для Telegram на русском языке.
    
    Правила:
    1. Сделай цепляющий заголовок с 1 подходящим эмодзи в начале (выдели жирным через <b>заголовок</b>).
    2. Суть новости раскрой в 2–3 коротких абзацах простым языком («на пальцах»), без воды.
    3. Добавь 1 абзац с выводом: почему это важно или как пригодится людям.
    4. Используй только HTML-теги <b></b> и <i></i>. Не используй символы ** или #.
    5. Длина поста: 500–850 символов. Без хэштегов и ссылок в конце.

    Исходный заголовок: {title}
    Исходный текст: {summary}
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
    response.raise_for_status()

def main():
    history = load_history()
    for feed_url in RSS_FEEDS:
        feed = feedparser.parse(feed_url)
        for entry in feed.entries[:10]:
            link = entry.get("link", "")
            title = entry.get("title", "")
            summary = entry.get("summary", "")
            
            if not link or link in history:
                continue
                
            full_text = (title + " " + summary).lower()
            if any(word in full_text for word in AI_KEYWORDS):
                print(f"Найдена новость: {title}")
                try:
                    post_text = rewrite_post(title, summary[:1500])
                    send_to_telegram(post_text)
                    history.append(link)
                    save_history(history)
                    print("Пост опубликован!")
                    return
                except Exception as e:
                    print(f"Ошибка: {e}")

if __name__ == "__main__":
    main()
