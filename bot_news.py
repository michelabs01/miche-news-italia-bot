import os, json, time, random, hashlib, feedparser, requests

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "@miche_news").strip()
SEEN_FILE, FEEDS_FILE = "seen_articles.json", "feeds.json"

def load_seen():
    return json.load(open(SEEN_FILE, encoding="utf-8")) if os.path.exists(SEEN_FILE) else []

def save_seen(lst):
    json.dump(lst[-2000:], open(SEEN_FILE, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

def article_hash(title, link):
    return hashlib.sha256(f"{title.strip()}|{link.strip()}".encode("utf-8")).hexdigest()[:16]

def publisher_key(name):
    return name.strip().lower() if name.startswith("Lazio - ") else name.split(" - ")[0].strip().lower()

def fetch_new_articles(seen_set):
    feeds = json.load(open(FEEDS_FILE, encoding="utf-8"))
    h = {"User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"}
    nat_pub, laz_pub = {}, {}
    for f in feeds:
        name, url = f["name"], f["url"]
        pub = publisher_key(name)
        target = laz_pub if name.startswith("Lazio - ") else nat_pub
        try:
            r = requests.get(url, headers=h, timeout=8)
            if r.status_code != 200:
                continue
            for e in feedparser.parse(r.content).entries[:3]:
                t, lk = e.get("title", "").strip(), e.get("link", "").strip()
                sm = e.get("summary", e.get("description", "")).strip()
                if t and lk:
                    aid = article_hash(t, lk)
                    if aid not in seen_set:
                        target.setdefault(pub, []).append({"id": aid, "source": name, "title": t, "summary": sm[:400], "link": lk})
        except Exception:
            pass
    np, lp = list(nat_pub.keys()), list(laz_pub.keys())
    random.shuffle(np)
    random.shuffle(lp)
    sel = [random.choice(nat_pub[p]) for p in np[:5]] + [random.choice(laz_pub[p]) for p in lp[:3]]
    random.shuffle(sel)
    return sel

def summarize_with_gemini(art):
    fb = f"📰 <b>{art['source']}</b>\n<b>{art['title']}</b>\n\n🔗 <a href=\"{art['link']}\">Leggi su {art['source']}</a>"
    if not GEMINI_API_KEY:
        return fb
    ep = "https://" + "https://googleapis.com" + "/v1beta/models/gemini-2.5-flash:generateContent?key=" + GEMINI_API_KEY
    prompt = (
        "Sei il redattore capo di una rassegna stampa italiana neutra. Scrivi un breve post Telegram (max 3-4 righe).\n"
        "Regole: 1) Solo HTML semplice (<b>, <i>, <a href=\"...\">), NO Markdown. "
        "2) Emoji pertinente + testata in grassetto. 3) Riassunto oggettivo in 2 righe. "
        "4) Chiudi con: 🔗 <a href=\"URL\">Leggi su TESTATA</a>\n\n"
        f"TESTATA: {art['source']}\nTITOLO: {art['title']}\nESTRATTO: {art['summary']}\nURL: {art['link']}"
    )
    try:
        r = requests.post(ep, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=15)
        r.raise_for_status()
        txt = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        return txt.replace("```html", "").replace("```", "").strip()
    except Exception:
        return fb

def send_telegram_message(html_text):
    url = "https://" + "api.telegram.org" + "/bot" + TELEGRAM_TOKEN + "/sendMessage"
    try:
        r = requests.post(url, json={"chat_id": CHANNEL_ID, "text": html_text, "parse_mode": "HTML"}, timeout=10)
        return r.status_code == 200
    except Exception:
        return False

def main():
    if not TELEGRAM_TOKEN:
        return
    seen = load_seen()
    for art in fetch_new_articles(set(seen)):
        if send_telegram_message(summarize_with_gemini(art)):
            seen.append(art["id"])
            print(f"[OK] {art['source']}: {art['title'][:45]}...")
            time.sleep(1.5)
    save_seen(seen)

if __name__ == "__main__":
    main()
