# 📰 Miche News Italia Bot — Rassegna Stampa Automatizzata (34 Fonti Nazionali & Locali + Google Gemini + GitHub Actions)

**Canale Telegram Live:** [t.me/miche_news](https://t.me) (`@miche_news`)

**Obiettivo del Progetto:** aggregatore giornalistico serverless e automatizzato 24/7 che monitora 34 feed RSS ufficiali (nazionali, economia, tech, 20 regioni e Lazio), sintetizzati tramite **Google Gemini 2.5 Flash** e pubblicati su Telegram.

## 1. Architettura e Funzionamento
- **Pipeline:** Esecuzione via GitHub Actions ogni 30 minuti (`bot_news.py`).
- **Intelligenza Artificiale:** Sintesi neutrale in formato HTML tramite Google Gemini API.
- **Deduplicazione:** Controllo hash SHA-256 (`Titolo + URL`) tramite il file `seen_articles.json`.

## 2. Sicurezza e Gestione Fonti
- **Sicurezza (*Security by Design*):** Credenziali e token (Telegram e Gemini) gestiti esclusivamente tramite *GitHub Repository Secrets*.
- **Bilanciamento:** Rotazione equa delle fonti (`MAX_NEWS_PER_RUN = 8`) per evitare la saturazione del canale da parte di un singolo editore.

## 3. Fonti Monitorate (`feeds.json`)
- **Nazionali, Agenzie, Tech & Sport (26):** ANSA - Ultima Ora, ANSA - Cronaca, ANSA - Politica, ANSA - Mondo, ANSA - Economia, ANSA - Tecnologia, La Repubblica, Corriere della Sera, Il Sole 24 Ore, Il Messaggero, Il Fatto Quotidiano, Il Manifesto, Il Foglio, Internazionale, HuffPost Italia, Open Online, Adnkronos, Sky TG24, Rai News, TGCOM24, Wired Italia, HDblog, Punto Informatico, Cybersecurity360, Tom's Hardware Italia, La Gazzetta dello Sport.
- **Focus Lazio (4):** Il Messaggero Roma, RietiLife, Castelli Notizie, Il Faro Online.
- **Copertura Regionale (4):** Valle d'Aosta - AostaSera, Trentino-Alto Adige - Il Dolomiti, Basilicata - Basilicata24, Sardegna - Casteddu Online.
