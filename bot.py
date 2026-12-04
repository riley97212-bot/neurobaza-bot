import os
import json
import requests
from groq import Groq

CHANNEL_ID = "@neurobaza_ai_news"
TG_TOKEN = os.environ["TG_TOKEN"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]
HISTORY_FILE = "posted.json"

HEADERS = {
    "User-Agent": "NeuroBazaBot/1.0",
    "Accept": "application/vnd.github.v3+json"
}

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-500:], f, ensure_ascii=False, indent=2)

def rewrite_post(title, description):
    client = Groq(api_key=GROQ_API_KEY)
    prompt = f"""
    Ты — автор популярного Telegram-канала «НейроБаза | ИИ новости».
    На основе информации о новом трендовом ИИ-проекте или инструменте напиши интересный, живой и понятный пост для Telegram на русском языке.
    
    Правила:
    1. Сделай цепляющий заголовок на русском языке с 1 подходящим эмодзи в начале (выдели жирным через <b>заголовок</b>).
    2. Объясни простым языком («на пальцах»), что это за нейросеть или инструмент и что он умеет делать.
    3. Добавь 1 абзац с выводом: кому и как это пригодится в работе или жизни.
    4. Используй только HTML-теги <b></b> и <i></i>. Не используй символы ** или #.
    5. Длина поста: 500–850 символов. Без хэштегов и ссылок в конце.

    Название проекта: {title}
    Описание: {description}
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
    
    # Прямой запрос к официальному API GitHub для поиска свежих ИИ-проектов
    api_url = "https://github.com"
    
    print("Запрашиваю свежие ИИ-проекты из GitHub API...")
    try:
        resp = requests.get(api_url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        items = resp.json().get("items", [])
        print(f"Получено проектов: {len(items)}")
    except Exception as e:
        print(f"Ошибка загрузки: {e}")
        return

    for item in items:
        repo_id = str(item.get("id", ""))
        name = item.get("name", "")
        desc = item.get("description") or ""
        
        # Пропускаем проекты без описания или уже опубликованные
        if not repo_id or not desc or len(desc) < 20 or repo_id in history:
            continue
            
        print(f"Беру в работу: {name} - {desc}")
        try:
            post_text = rewrite_post(name, desc)
            send_to_telegram(post_text)
            history.append(repo_id)
            save_history(history)
            print("УСПЕХ! Пост опубликован в канал!")
            return
        except Exception as e:
            print(f"Ошибка при обработке или отправке: {e}")

    print("Подходящих новых проектов пока не найдено.")

if __name__ == "__main__":
    main()
