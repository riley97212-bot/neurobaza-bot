import os
import json
import urllib.request
import xml.etree.ElementTree as ET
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

def rewrite_post(title, summary):
    client = Groq(api_key=GROQ_API_KEY)
    prompt = f"""
    Ты — автор популярного Telegram-канала «НейроБаза | ИИ новости».
    Переведи и перепиши это открытие/новость из мира искусственного интеллекта в живой, захватывающий и понятный пост для Telegram на русском языке.
    
    Правила:
    1. Цепляющий заголовок с 1 подходящим эмодзи в начале (выдели жирным через <b>заголовок</b>).
    2. Суть простым языком («на пальцах») в 2–3 коротких абзацах, без сложных терминов.
    3. 1 абзац с выводом: как это изменит технологии или пригодится обычным людям в будущем.
    4. Используй только HTML-теги <b></b> и <i></i>. Не используй ** или #.
    5. Длина поста: 500–850 символов. Без хэштегов и ссылок в конце.

    Заголовок: {title}
    Описание: {summary}
    """
    chat_completion = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="llama-3.3-70b-versatile",
        temperature=0.7,
    )
    return chat_completion.choices[0].message.content.strip()

def send_to_telegram(text):
    url = f"https://telegram.org{TG_TOKEN}/sendMessage"
    payload = {"chat_id": CHANNEL_ID, "text": text, "parse_mode": "HTML"}
    response = requests.post(url, json=payload)
    if not response.ok:
        print(f"Ошибка Telegram: {response.text}")
    response.raise_for_status()

def main():
    history = load_history()
    url = "http://arxiv.org"
    print("Скачиваю свежие данные из arXiv AI...")
    
    xml_data = urllib.request.urlopen(url, timeout=20).read()
    root = ET.fromstring(xml_data)
    ns = {"atom": "http://w3.org"}
    entries = root.findall("atom:entry", ns)
    print(f"Получено записей: {len(entries)}")

    for entry in entries:
        entry_id = entry.find("atom:id", ns).text.strip()
        title = entry.find("atom:title", ns).text.strip().replace("\n", " ")
        summary = entry.find("atom:summary", ns).text.strip().replace("\n", " ")

        if entry_id in history:
            continue

        print(f"Публикую: {title}")
        post_text = rewrite_post(title, summary[:1500])
        send_to_telegram(post_text)
        history.append(entry_id)
        save_history(history)
        print("ГОТОВО! Пост отправлен в Telegram!")
        return

if __name__ == "__main__":
    main()
