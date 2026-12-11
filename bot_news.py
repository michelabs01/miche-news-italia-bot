import os, json, time, random, hashlib, html, feedparser, requests

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "@miche_news").strip()
SEEN_FILE, FEEDS_FILE = "seen_articles.json", "feeds.json"

def load_seen():
    return json.load(open(SEEN_FILE, encoding="utf-8")) if os.path.exists(SEEN_FILE) else []

def save_seen(lst):
    json.dump(lst[-2000:], open(SEEN_FILE, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

def article_hash(title, link):
    norm = "".join(c for c in title.lower() if c.isalnum())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]

def publisher_key(name):
    return name.strip().lower() if name.startswith("Lazio - ") else name.split(" - ")[0].strip().lower()

def clean_text(txt):
    txt = html.unescape(txt or "").strip()
    try:
        fixed = txt.encode("latin-1").decode("utf-8")
        if any(c in txt for c in ("Ã", "â€", "Â")):
            txt = fixed
    except Exception:
        pass
    return " ".join(txt.split())

def parse_feed(url):
    h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"}
    try:
        r = requests.get(url, headers=h, timeout=10)
        if r.status_code == 200:
            try:
                raw_txt = r.content.decode("utf-8")
            except UnicodeDecodeError:
                raw_txt = r.content.decode("windows-1252", errors="replace")
            return feedparser.parse(raw_txt).entries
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
        entries = parse_feed(url)
        print(f"[FEED] {name}: {len(entries)} articoli letti")
        for e in entries[:15]:
            raw_t = e.get("title", "").split(" - ")[0] if "news.google" in e.get("link", "") else e.get("title", "")
            t = clean_text(raw_t)
            lk = e.get("link", "").strip()
            if t and lk:
                aid = article_hash(t, lk)
                if aid not in seen_set:
                    seen_set.add(aid)
                    target.setdefault(pub, []).append({"id": aid, "source": name, "title": t, "link": lk})
    np, lp = list(nat_pub.keys()), list(laz_pub.keys())
    random.shuffle(np)
    random.shuffle(lp)
    sel = [random.choice(nat_pub[p]) for p in np[:6]] + [random.choice(laz_pub[p]) for p in lp[:4]]
    random.shuffle(sel)
    print(f"[INFO] Selezionati: {min(6, len(np))} nazionali + {min(4, len(lp))} Lazio")
    return sel

def format_post(art):
    src = html.escape(art["source"])
    title = html.escape(art["title"])
    return f"📰 <b>{src}</b>\n<b>{title}</b>\n\n🔗 <a href=\"{art['link']}\">Leggi su {src}</a>"

def send_telegram_message(html_text):
    base_tg = "https:" + "//" + "api.telegram.org/bot"
    url = f"{base_tg}{TELEGRAM_TOKEN}/sendMessage"
    try:
        r = requests.post(url, json={"chat_id": CHANNEL_ID, "text": html_text, "parse_mode": "HTML", "disable_web_page_preview": True}, timeout=10)
        return r.status_code == 200
    except Exception:
        return False

def main():
    if not TELEGRAM_TOKEN:
        return
    seen = load_seen()
    for art in fetch_new_articles(set(seen)):
        if send_telegram_message(format_post(art)):
            seen.append(art["id"])
            print(f"[OK] Pubblicato {art['source']}: {art['title'][:45]}...")
            time.sleep(1.5)
    save_seen(seen)

if __name__ == "__main__":
    main()
