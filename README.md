# 📰 Miche News Italia Bot — Rassegna Stampa Automatizzata (30 Fonti IT + Google Gemini + GitHub Actions)

> **Canale Telegram Live:** [t.me/miche_news](https://t.me) (`@miche_news`)  
> **Obiettivo del Progetto:** realizzare un aggregatore giornalistico completamente **serverless, gratuito e automatizzato 24/7** che monitora ogni 30 minuti i feed RSS ufficiali delle **30 principali testate italiane** (generaliste, economiche, tecnologiche e bollettini ufficiali **CSIRT Italia / ACN**), sintetizza le notizie nuove tramite **Google Gemini 2.5 Flash** e le pubblica in tempo reale su Telegram citando sempre fonte e link diretto.

![Pipeline Serverless Miche News Italia Bot](assets/news-pipeline.gif)

---

## 1. Come Funziona (Spiegazione Semplice & Panoramica Tecnica)

Invece di lasciare un server acceso 24 ore su 24 con costi fissi di hosting, questo progetto sfrutta **GitHub Actions** come motore di esecuzione schedulato (*cron* ogni 30 minuti) e **Git** stesso come database leggero per ricordare gli articoli già pubblicati:

```mermaid
flowchart LR
    CRON["⏰ GitHub Actions\n(Cron ogni 30 min)"] --> PY["🐍 Script Python\n(bot_news.py)"]
    RSS["📡 30 Feed RSS\nTestate Italiane"] --> PY
    DB[("🗂️ seen_articles.json\n(Hash SHA-256)")] <--> PY
    PY -- "Nuove notizie" --> AI["✨ Google Gemini API\n(Sintesi Neutra HTML)"]
    AI --> TG["📲 Telegram Bot API\n(@miche_news)"]
    PY -- "Auto-commit stato" --> DB
```

![Infografica Architettura Miche News Italia Bot](assets/architettura-news-bot.png)
*🔍 Suggerimento: clicca sull'infografica qui sopra per aprirla a schermo intero ad alta risoluzione (4500x3000 px) e fare zoom.*

---

## 2. Scelte Progettuali e Buone Pratiche di Sicurezza (*Security by Design*)

Anche in un progetto di automazione personale sono state applicate pratiche concrete di **DevSecOps**:

| Ambito | Soluzione Implementata | Beneficio Tecnico e di Sicurezza |
| :--- | :--- | :--- |
| **Gestione Credenziali** | Uso esclusivo di **GitHub Repository Secrets** (`TELEGRAM_TOKEN`, `GEMINI_API_KEY`). | Nessuna chiave API o token è presente nel codice sorgente o nella cronologia Git. |
| **Minimo Privilegio (*Least Privilege*)** | Bot Telegram configurato sul canale con il solo permesso **`Post Messages`**. | Anche in caso di compromissione del token, il bot non può modificare impostazioni, aggiungere utenti o cancellare il canale. |
| **Deduplicazione Deterministica** | Calcolo di un hash **SHA-256** (`Titolo + URL`) salvato in `seen_articles.json`. | Evita qualsiasi ripubblicazione duplicata mantenendo il file leggero (ultimi 1.500 hash). |
| **Resilienza & Graceful Fallback** | Gestione timeout HTTP/SSL per singoli feed esterni + fallback automatico se l'API AI non risponde. | Un singolo sito lento o un rate-limit temporaneo non blocca mai la pubblicazione delle altre notizie. |
| **Trasparenza & Citazione Fonti** | Ogni post cita esplicitamente la testata e fornisce il link diretto all'articolo originale. | Rispetto del diritto d'autore e verificabilità immediata della notizia da parte dell'utente. |

---

## 3. Le 30 Fonti Italiane Monitorate (`feeds.json`)

* **Agenzie e Generalisti:** ANSA (*Ultima Ora, Cronaca, Politica, Mondo, Economia, Tecnologia*), Adnkronos, AGI, La Repubblica, Corriere della Sera, La Stampa, Il Messaggero, Il Fatto Quotidiano, Il Giornale, Libero Quotidiano, Avvenire, Il Manifesto, Il Post, Open Online, Fanpage.it.
* **TV & All-News:** Sky TG24, Rai News, TGCOM24.
* **Economia & Finanza:** Il Sole 24 Ore.
* **Tecnologia, Cybersecurity & Istituzioni:** Wired Italia, HDblog, Punto Informatico, Red Hot Cyber, **CSIRT Italia (ACN)**.
* **Sport:** La Gazzetta dello Sport.

---

## 4. Struttura del Repository

```text
miche-news-italia-bot/
├── .github/workflows/
│   └── news-bot.yml          # Pipeline CI/CD GitHub Actions (cron ogni 30 min + auto-commit)
├── assets/
│   ├── news-pipeline.gif     # Animazione visiva del flusso dati
│   └── architettura-news-bot.png # Infografica ad alta risoluzione (300 DPI)
├── bot_news.py               # Motore Python (parsing RSS, deduplicazione SHA-256, Gemini API, Telegram API)
├── feeds.json                # Configurazione delle 30 sorgenti RSS italiane
├── seen_articles.json        # Memoria persistente degli hash già pubblicati
└── README.md                 # Documentazione architetturale
```
