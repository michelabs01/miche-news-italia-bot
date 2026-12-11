# 📰 Miche Edicola Italia Bot (`@miche_news`)

Rassegna stampa Telegram automatizzata tramite **GitHub Actions** che pubblica ogni **2 ore** (`0 */2 * * *`) **10 notizie** bilanciate e pulite:
- **6 notizie nazionali** (a rotazione casuale tra le testate nazionali e sportive su Lazio & Roma).
- **4 notizie locali del Lazio** (a rotazione casuale tra le testate regionali e sportive romane).

## 🗞️ Testate Nazionali (21)
- ANSA - Ultima Ora
- La Repubblica
- Corriere della Sera
- Il Sole 24 Ore
- Il Messaggero
- Il Fatto Quotidiano
- Il Manifesto
- Il Foglio
- HuffPost Italia
- Open Online
- Adnkronos
- Sky TG24
- Rai News
- TGCOM24
- Wired Italia
- HDblog
- Punto Informatico
- Cybersecurity360
- Tom's Hardware Italia
- Corriere dello Sport - Lazio & Roma
- La Gazzetta dello Sport - Lazio & Roma

## 🏛️ Testate Locali Lazio & Sport Roma (9)
- Il Messaggero Roma
- Castelli Notizie
- Tiburno Tv
- Dentro Magazine
- La Tiburtina News
- Gazzetta di Roma
- Roma Daily News
- La Lazio Siamo Noi
- Voce Giallorossa

## ⚙️ File principali
- `bot_news.py`: parser RSS con decodifica automatica UTF-8 / Windows-1252, deduplica su `seen_articles.json` e invio a `@miche_news`.
- `feeds.json`: elenco delle fonti RSS attive.
- `.github/workflows/news-bot.yml`: workflow automatico ogni 2 ore.

## 🛠️ Comandi rapidi da CLI (Ubuntu)
```bash
cd ~/miche-news-italia-bot
nano feeds.json
python3 -m json.tool feeds.json > /dev/null && echo "JSON OK"
git pull --rebase && git add feeds.json && git commit -m "Aggiorna testate feeds.json" && git push
```
