# 🏢 DN AI Office

AI агенттерден тұратын 3D офис. Агенттер қысқа вертикал видеоларды өздері ойлап табады, жасайды, монтаждайды, жариялайды және комменттерге жауап береді. Бәрі **тегін** құралдармен жұмыс істейді.

![agents](https://img.shields.io/badge/agents-9-orange) ![cost](https://img.shields.io/badge/cost-%240-green)

## Команда

| Агент | Жұмысы |
|---|---|
| 👔 Бастық (CEO) | Мақсат пен стратегияны анықтайды, видеоны сізге тексеруге жібереді |
| 📋 Менеджер | Тапсырмаларды бөледі |
| 💡 Идея іздеуші | Google Trends бойынша идея табады, тілді өзі таңдайды |
| 📊 Аналитик | Ең жақсы идеяны таңдайды, YouTube статистикасын жинайды |
| ✍️ Сценарист | Сценарий, тақырып, сипаттама, хэштег жазады |
| 🎬 Видео жасаушы | Дауыс (edge-tts) + кадрлар (Pexels) |
| ✂️ Монтажшы | ffmpeg: 1080×1920, субтитр, музыка |
| 📤 Жүктеуші | YouTube Shorts, Telegram (TikTok, Instagram — 2-кезең) |
| 💬 Коммент менеджері | YouTube комменттеріне жауап дайындайды/жібереді |

## Іске қосу

1. Python 3.10+ және ffmpeg керек: `winget install Gyan.FFmpeg`
2. `start.bat` файлын екі рет басыңыз. Бірінші рет өзі орнатады, `.env` жасайды және браузерде `http://localhost:8765` ашады.
3. Кілттерсіз де **демо режимде** жұмыс істейді: видео жасалады, бірақ ешқайда жүктелмейді.

## Тегін кілттер (`.env` файлына)

| Не | Қайдан | `.env` |
|---|---|---|
| 🧠 AI ми | [Groq](https://console.groq.com/keys) немесе [Gemini](https://aistudio.google.com/apikey) немесе өз [freellmapi](https://github.com/scsc7mkj6r-jpg/freellmapi) | `LLM_API_KEY`, `LLM_API_KEY_2` |
| 🎞 Кадрлар | [Pexels API](https://www.pexels.com/api/) | `PEXELS_API_KEY` |
| ✈ Telegram | Telegram-да @BotFather → `/newbot`; ботты арнаңызға админ етіңіз | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID=@арна_аты` |
| ▶ YouTube | Төмендегі нұсқау | `client_secret.json` |

`.env` өзгерген соң серверді қайта қосыңыз.

### YouTube қосу (бір рет, ~10 минут)
1. [Google Cloud Console](https://console.cloud.google.com/) → жаңа жоба.
2. **APIs & Services → Library → YouTube Data API v3 → Enable**.
3. **OAuth consent screen**: External, өз email-іңізді **Test users** тізіміне қосыңыз.
4. **Credentials → Create credentials → OAuth client ID → Desktop app** → JSON-ды жүктеп, жоба папкасына `client_secret.json` деп салыңыз.
5. Серверді қайта қосып, офистегі **«▶ YouTube аккаунтын қосу»** батырмасын басыңыз.

> Тегін квота: күніне шамамен 6 видео жүктеуге жетеді.

## Қауіпсіздік және табыс
- Әдепкі бойынша әр видеоны **сіз мақұлдайсыз** (`AUTO_PUBLISH=false`). Толық автоматты, сапасыз контентті YouTube монетизациядан шығарады, ал аккаунт бұғатталуы мүмкін.
- Комменттерге жауаптар да әдепкі бойынша мақұлдауды күтеді (`COMMENT_AUTO_REPLY=false`).
- Фондық музыка керек болса, авторлық құқығы жоқ `.mp3` файлдарын `assets/music/` папкасына салыңыз.
- Табысқа кепілдік жоқ: нәтиже тақырыпқа, сапаға және тұрақтылыққа байланысты.

## Құрылымы
```
server.py            веб-сервер, API, WebSocket
office/agents.py     агенттер және видео конвейері
office/llm.py        AI ми (кез келген OpenAI-compatible API) + демо режим
office/media.py      трендтер, edge-tts, Pexels, ffmpeg
office/platforms.py  YouTube, Telegram (TikTok/Instagram — 2-кезең)
office/state.py      офис күйі (data/state.json)
web/                 3D офис (Three.js) және басқару панелі
```

## Жол картасы
- [x] 1-кезең: 3D офис, 9 агент, видео жасау, YouTube + Telegram
- [ ] 2-кезең: TikTok Content Posting API, Instagram Graph API
- [ ] 3-кезең: аналитика бойынша бастықтың стратегиясы, A/B тақырыптар, көп арна
