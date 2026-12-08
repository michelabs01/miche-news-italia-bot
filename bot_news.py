import os
import json
import time
import hashlib
import feedparser
import requests

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "@miche_news").strip()
MAX_NEWS_PER_RUN = 5

SEEN_FILE = "seen_articles.json"
FEEDS_FILE = "feeds.json"

def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_seen(seen_list):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(seen_list[-1500:], f, indent=2, ensure_ascii=False)

def article_hash(title, link):
    raw = f"{title.strip()}|{link.strip()}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]

def fetch_new_articles(seen_set):
    with open(FEEDS_FILE, "r", encoding="utf-8") as f:
        feeds = json.load(f)

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"}
    candidates = []

    for feed in feeds:
        source_name = feed["name"]
        url = feed["url"]
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            parsed = feedparser.parse(resp.content)
            for entry in parsed.entries[:2]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                summary = entry.get("summary", entry.get("description", "")).strip()
                if not title or not link:
                    continue
                aid = article_hash(title, link)
                if aid not in seen_set:
                    candidates.append({
                        "id": aid,
                        "source": source_name,
                        "title": title,
                        "summary": summary[:400],
                        "link": link
                    })
        except Exception as e:
            print(f"[WARN] Errore lettura feed {source_name}: {e}")

    return candidates

def summarize_with_gemini(article):
    if not GEMINI_API_KEY:
        return f"📰 <b>{article['source']}</b>\n<b>{article['title']}</b>\n\n🔗 <a href=\"{article['link']}\">Leggi l'articolo originale</a>"

    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    prompt = (
        "Sei il redattore capo di una rassegna stampa italiana neutra e autorevole. "
        "Scrivi un breve post per Telegram (massimo 3-4 righe) basato esclusivamente su questa notizia. "
        "Regole tassative:\n"
        "1. Usa SOLO tag HTML semplici supportati da Telegram (<b>, <i>, <a href=\"...\">). NON usare Markdown (** o #).\n"
        "2. Inizia con un'emoji pertinente seguita dal nome della testata in grassetto.\n"
        "3. Riassumi in modo chiaro, oggettivo e neutro i punti chiave in 2 righe.\n"
        "4. Chiudi SEMPRE con il link cliccabile esatto: 🔗 <a href=\"URL\">Leggi su TESTATA</a>\n\n"
        f"TESTATA: {article['source']}\n"
        f"TITOLO: {article['title']}\n"
        f"ESTRATTO: {article['summary']}\n"
        f"URL: {article['link']}"
    )

    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        r = requests.post(endpoint, json=payload, timeout=20)
        r.raise_for_status()
        data = r.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        text = text.replace("```html", "").replace("```", "").strip()
        return text
    except Exception as e:
        print(f"[WARN] Fallback senza Gemini per '{article['title']}': {e}")
        return f"📰 <b>{article['source']}</b>\n<b>{article['title']}</b>\n\n🔗 <a href=\"{article['link']}\">Leggi su {article['source']}</a>"

def send_telegram_message(html_text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHANNEL_ID,
        "text": html_text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    }
    r = requests.post(url, json=payload, timeout=15)
    if r.status_code != 200:
        print(f"[ERR] Telegram API ({r.status_code}): {r.text}")
        return False
    return True

def main():
    if not TELEGRAM_TOKEN:
        print("[ERR] Variabile TELEGRAM_TOKEN mancante!")
        return

    seen = load_seen()
    seen_set = set(seen)
    new_articles = fetch_new_articles(seen_set)
    print(f"[INFO] Trovati {len(new_articles)} nuovi articoli dalle 30 testate.")

    if not new_articles:
        print("[INFO] Nessuna nuova notizia da pubblicare.")
        return

    # Se è il primissimo avvio (seen vuoto), segna come già visti quelli vecchi e pubblica solo gli ultimi 5 freschi
    if len(seen) == 0 and len(new_articles) > MAX_NEWS_PER_RUN:
        for old_art in new_articles[MAX_NEWS_PER_RUN:]:
            seen.append(old_art["id"])
        to_publish = new_articles[:MAX_NEWS_PER_RUN]
    else:
        to_publish = new_articles[:MAX_NEWS_PER_RUN]

    published_count = 0
    for art in to_publish:
        msg = summarize_with_gemini(art)
        if send_telegram_message(msg):
            seen.append(art["id"])
            published_count += 1
            print(f"[OK] Pubblicato: {art['source']} - {art['title'][:50]}...")
            time.sleep(3)

    save_seen(seen)
    print(f"[FINE] Pubblicati {published_count} articoli su {CHANNEL_ID}.")

if __name__ == "__main__":
    main()
