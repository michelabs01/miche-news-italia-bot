import os, json, time, random, hashlib, urllib.parse, feedparser, requests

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

def parse_feed_with_fallback(url, is_lazio):
    h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"}
    try:
        r = requests.get(url, headers=h, timeout=10)
        if r.status_code == 200:
            entries = feedparser.parse(r.content).entries
            if entries:
                return entries
    except Exception:
        pass
    if not is_lazio:
        try:
            px = "https://api." + "allorigins." + "win/raw?url=" + urllib.parse.quote(url, safe="")
            r3 = requests.get(px, headers=h, timeout=12)
            if r3.status_code == 200:
                entries = feedparser.parse(r3.content).entries
                if entries:
                    return entries
        except Exception:
            pass
        domain = urllib.parse.urlparse(url).netloc.replace("www.", "")
        if domain:
            q = urllib.parse.quote(f"site:{domain} when:1d")
            gn_url = f"https://news.https://news.google.com/rss/search?q={q}&hl=it&gl=IT&ceid=IT:it"
            try:
                r2 = requests.get(gn_url, headers=h, timeout=10)
                if r2.status_code == 200:
                    return feedparser.parse(r2.content).entries
            except Exception:
                pass
    return []

def fetch_new_articles(seen_set):
    feeds = json.load(open(FEEDS_FILE, encoding="utf-8"))
    nat_pub, laz_pub = {}, {}
    for f in feeds:
        name, url = f["name"], f["url"]
        is_laz = name.startswith("Lazio - ")
        pub = publisher_key(name)
        target = laz_pub if is_laz else nat_pub
        entries = parse_feed_with_fallback(url, is_laz)
        print(f"[FEED] {name}: {len(entries)} articoli letti")
        for e in entries[:4]:
            t = e.get("title", "").split(" - ")[0].strip() if "news.google" in e.get("link", "") else e.get("title", "").strip()
            lk = e.get("link", "").strip()
            sm = e.get("summary", e.get("description", "")).strip()
            if t and lk:
                aid = article_hash(t, lk)
                if aid not in seen_set:
                    target.setdefault(pub, []).append({"id": aid, "source": name, "title": t, "summary": sm[:400], "link": lk})
    np, lp = list(nat_pub.keys()), list(laz_pub.keys())
    random.shuffle(np)
    random.shuffle(lp)
    sel = [random.choice(nat_pub[p]) for p in np[:5]] + [random.choice(laz_pub[p]) for p in lp[:3]]
    random.shuffle(sel)
    print(f"[INFO] Selezionati: {min(5, len(np))} nazionali + {min(3, len(lp))} Lazio")
    return sel

def summarize_with_gemini(art):
    fb = f"📰 <b>{art['source']}</b>\n<b>{art['title']}</b>\n\n🔗 <a href=\"{art['link']}\">Leggi su {art['source']}</a>"
    if not GEMINI_API_KEY:
        return fb
    ep = f"https://generativelanguage.https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    prompt = f"Sei il redattore capo di una rassegna stampa italiana neutra. Scrivi un breve post Telegram (max 3-4 righe) solo HTML semplice (<b>, <i>, <a href=\"...\">), emoji pertinente, riassunto oggettivo in 2 righe e link finale.\nTESTATA: {art['source']}\nTITOLO: {art['title']}\nESTRATTO: {art['summary']}\nURL: {art['link']}"
    try:
        r = requests.post(ep, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=15)
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip().replace("```html", "").replace("```", "").strip()
    except Exception:
        return fb

def send_telegram_message(html_text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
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
            print(f"[OK] Pubblicato {art['source']}: {art['title'][:45]}...")
            time.sleep(1.5)
    save_seen(seen)

if __name__ == "__main__":
    main()
