import os, json, time, random, hashlib, html, feedparser, requests

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "@miche_news").strip()
SEEN_FILE, FEEDS_FILE, HIST_FILE = "seen_articles.json", "feeds.json", "source_history.json"

def load_json(path, default):
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception:
            pass
    return default

def save_json(path, data):
    json.dump(data, open(path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

def article_hash(title):
    norm = "".join(c for c in title.lower() if c.isalnum())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]

def publisher_key(name):
    return name.strip().lower() if name.startswith("Lazio - ") else name.split(" - ")[0].strip().lower()

import re
def clean_text(txt):
    txt = html.unescape(txt or "").strip()
    try:
        fixed = txt.encode("latin-1").decode("utf-8")
        if any(c in txt for c in ("Ã", "â€", "Â")):
            txt = fixed
    except Exception:
        pass
    txt = re.sub(r"\b([ldcnsmLDCNSM]|un|all|dell|nell|sull)\?([aeiouàèéìòùAEIOUÀÈÉÌÒÙ])", r"\1’\2", txt)
    return " ".join(txt.split())

def parse_telegram_channel(chan):
    p = "https:" + "//"
    url = f"{p}t.me/s/{chan}"
    h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"}
    out = []
    try:
        r = requests.get(url, headers=h, timeout=12)
        if r.status_code == 200:
            blocks = re.findall(r"data-post=\"([^\"]+)\".*?js-message_text[^>]*>(.*?)</div>", r.text, re.S)
            for post_id, raw_html in blocks[-15:]:
                txt = re.sub(r"<br\s*/?>", "\n", raw_html)
                txt = re.sub(r"<[^>]+>", " ", txt)
                lines = [clean_text(ln) for ln in txt.splitlines() if len(clean_text(ln)) > 15]
                if lines:
                    title = lines[0][:160] + ("..." if len(lines[0]) > 160 else "")
                    out.append({"title": title, "link": f"{p}t.me/{post_id}"})
    except Exception as ex:
        print(f"  [ERR] TG {chan}: {type(ex).__name__}")
    return out

def parse_feed(url):
    if url.startswith("telegram://"):
        return parse_telegram_channel(url.replace("telegram://", "", 1).strip("/"))
    h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"}
    try:
        r = requests.get(url, headers=h, timeout=12)
        if r.status_code == 200:
            try:
                raw_txt = r.content.decode("utf-8")
            except UnicodeDecodeError:
                raw_txt = r.content.decode("windows-1252", errors="replace")
            return feedparser.parse(raw_txt).entries
        else:
            print(f"  [WARN] HTTP {r.status_code} su {url[:45]}...")
    except Exception as ex:
        print(f"  [ERR] {type(ex).__name__} su {url[:45]}...")
    return []

def sort_by_least_recent(pubs, hist):
    random.shuffle(pubs)
    return sorted(pubs, key=lambda p: hist.get(p, 0))

def fetch_new_articles(seen_set, hist):
    feeds = load_json(FEEDS_FILE, [])
    nat_pub, laz_pub = {}, {}
    for f in feeds:
        name, url = f["name"], f["url"]
        if "news.google" in url:
            time.sleep(1.5)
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
                aid = article_hash(t)
                if aid not in seen_set:
                    seen_set.add(aid)
                    target.setdefault(pub, []).append({"id": aid, "pub": pub, "source": name, "title": t, "link": lk})
    np = sort_by_least_recent(list(nat_pub.keys()), hist)
    lp = sort_by_least_recent(list(laz_pub.keys()), hist)
    sel = [nat_pub[p][0] for p in np[:6]] + [laz_pub[p][0] for p in lp[:4]]
    random.shuffle(sel)
    print(f"[INFO] Selezionati: {min(6, len(np))} nazionali + {min(4, len(lp))} Lazio")
    return sel

def format_post(art):
    src, title = html.escape(art["source"]), html.escape(art["title"])
    return f"📰 <b>{src}</b>\n<b>{title}</b>\n\n🔗 <a href=\"{art['link']}\">Leggi su {src}</a>"

def send_telegram_message(html_text):
    base_tg = "https:" + "//" + "api.telegram.org/bot"
    try:
        r = requests.post(f"{base_tg}{TELEGRAM_TOKEN}/sendMessage", json={"chat_id": CHANNEL_ID, "text": html_text, "parse_mode": "HTML", "disable_web_page_preview": True}, timeout=10)
        return r.status_code == 200
    except Exception:
        return False

def main():
    seen, hist = load_json(SEEN_FILE, []), load_json(HIST_FILE, {})
    articles = fetch_new_articles(set(seen), hist)
    if not TELEGRAM_TOKEN:
        print("[DRY RUN] Ecco i 10 articoli selezionati:")
        for a in articles:
            print(f" - [{a['source']}] {a['title']}")
        return
    now_ts = int(time.time())
    for art in articles:
        if send_telegram_message(format_post(art)):
            seen.append(art["id"])
            hist[art["pub"]] = now_ts
            print(f"[OK] Pubblicato {art['source']}: {art['title'][:45]}...")
            time.sleep(1.5)
    save_json(SEEN_FILE, seen[-2000:])
    save_json(HIST_FILE, hist)

if __name__ == "__main__":
    main()
