"""The AI team. Each step of the video pipeline is done by one agent in the office."""
from __future__ import annotations

import asyncio
import json
import shutil
import time
import traceback

from . import config, llm, media, platforms
from .state import office

_pipeline_lock = asyncio.Lock()

ROLE = {
    "ceo": "Сен — DN AI Office компаниясының бастығы (CEO). Компания қысқа вертикал видеолар "
           "(YouTube Shorts, TikTok, Reels, Telegram) жасап, аудитория жинап, табыс табады. "
           "Сапалы, пайдалы, түпнұсқа контентке сенесің; спам мен алдауға жол бермейсің.",
    "scout": "Сен — идея іздеуші агентсің. Трендтерге қарап, қысқа видеоға арналған вирустық, бірақ "
             "шынайы әрі пайдалы идеялар ұсынасың. Тілді (kk, ru, en) аудиторияға қарай өзің таңда.",
    "analyst": "Сен — аналитик агентсің. Идеяларды вирустылығы, бәсекесі, монетизацияға жарамдылығы "
               "және өткен видеолардың нәтижесі бойынша бағалайсың.",
    "writer": "Сен — сценарист агентсің. 30–45 секундтық вертикал видеоға сценарий жазасың: бірінші "
              "сөйлем — күшті ілмек (hook), қысқа сөйлемдер, нақты фактілер, соңында жазылуға шақыру. "
              "Ойдан шығарылған фактілер жазба.",
    "community": "Сен — коммент менеджерісің. Комменттерге қысқа, достық, адамша жауап бересің, "
                 "коммент тілінде. Дау-дамайға кірмейсің, спам мен қорлауға жауап бермейсің.",
}


async def work(agent: str, task: str, seconds: float = 0.6) -> None:
    office.set_agent(agent, "working", task)
    office.say(agent, task)
    await asyncio.sleep(seconds)  # lets the 3D office show the action


def idle(*agents: str) -> None:
    for a in agents:
        office.set_agent(a, "idle")


def history_summary() -> str:
    rows = []
    for v in office.videos[-15:]:
        if v.get("status") == "published":
            st = v.get("stats", {})
            rows.append(f"- {v['title']} ({v.get('language', '?')}): {st.get('viewCount', '?')} қаралым, "
                        f"{st.get('likeCount', '?')} лайк")
    return "\n".join(rows) or "Әлі жарияланған видео жоқ."


# ===================================================================== pipeline
async def make_video() -> None:
    if _pipeline_lock.locked():
        office.say("manager", "Бір видео әлі жасалып жатыр, кезекті күтеміз.", "warn")
        return
    async with _pipeline_lock:
        v = office.new_video()
        try:
            await _pipeline(v)
        except Exception as e:
            v["status"] = "failed"
            v["error"] = str(e)[:400]
            office.update_video(v)
            office.say("manager", f"Қате: {str(e)[:200]}", "error")
            traceback.print_exc()
        finally:
            for a in office.agents:
                if a != "community":
                    office.set_agent(a, "idle")


async def _pipeline(v: dict) -> None:
    # 1. CEO sets the direction
    await work("ceo", "Бүгінгі стратегияны анықтап жатыр")
    direction = await llm.chat(
        ROLE["ceo"],
        f"Компания мақсаты: {office.goal}\nИесінің нұсқауы: {office.boss_note or 'жоқ'}\n"
        f"Өткен видеолар:\n{history_summary()}\n\n"
        "Келесі видео үшін командаға 2–3 сөйлеммен нақты бағыт бер.", temperature=0.7)
    v["direction"] = direction.strip()[:600]
    office.say("ceo", v["direction"])
    office.handoff("ceo", "manager", "Стратегия")
    idle("ceo")

    # 2. Manager plans
    await work("manager", "Тапсырмаларды бөліп жатыр")
    office.say("manager", "Жоспар: идея → талдау → сценарий → дауыс пен кадр → монтаж → тексеру → жүктеу")
    office.handoff("manager", "scout", "Идея керек")
    idle("manager")

    # 3. Scout finds ideas
    await work("scout", f"Трендтерді зерттеп жатыр ({config.TRENDS_GEO} + әлем)")
    trends = await media.google_trends(config.TRENDS_GEO) + await media.google_trends("US")
    office.say("scout", "Трендтер: " + (", ".join(trends[:8]) or "қолжетімсіз, өз білімімен ізденеді"))
    ideas = await llm.chat_json(
        ROLE["scout"] + " ideas",
        f"Бастықтың бағыты: {direction}\nҚазіргі трендтер: {json.dumps(trends[:25], ensure_ascii=False)}\n"
        f"Өткен видеолар (қайталама):\n{history_summary()}\n\n"
        'Форматы: {"ideas":[{"title":"...","angle":"...","language":"kk|ru|en","why":"..."}]} — 5 идея.')
    ideas = ideas.get("ideas", ideas) if isinstance(ideas, dict) else ideas
    if not ideas:
        raise RuntimeError("Идея табылмады")
    v["ideas"] = ideas[:5]
    office.say("scout", "Идеялар: " + " | ".join(i.get("title", "?") for i in v["ideas"]))
    office.handoff("scout", "analyst", f"{len(v['ideas'])} идея")
    idle("scout")

    # 4. Analyst picks the best
    await work("analyst", "Идеяларды бағалап жатыр")
    pick = await llm.chat_json(
        ROLE["analyst"] + " choice",
        f"Идеялар: {json.dumps(v['ideas'], ensure_ascii=False)}\nӨткен нәтижелер:\n{history_summary()}\n\n"
        'Ең жақсысын таңда. Форматы: {"choice": <индекс 0-ден>, "reason": "..."}', temperature=0.3)
    idx = int(pick.get("choice", 0)) if isinstance(pick, dict) else 0
    idea = v["ideas"][max(0, min(idx, len(v["ideas"]) - 1))]
    v["idea"] = idea
    v["title"] = idea.get("title", "Видео")
    office.say("analyst", f"Таңдалды: «{v['title']}». {pick.get('reason', '') if isinstance(pick, dict) else ''}")
    office.update_video(v)
    office.handoff("analyst", "writer", "Таңдалған идея")
    idle("analyst")

    # 5. Writer
    v["status"] = "script"
    office.update_video(v)
    await work("writer", f"«{v['title']}» сценарийін жазып жатыр")
    script = await llm.chat_json(
        ROLE["writer"] + " сценарист",
        f"Идея: {json.dumps(idea, ensure_ascii=False)}\n\n"
        'Форматы: {"title":"<=70 таңба","language":"kk|ru|en","voice":"edge-tts дауыс атауы немесе бос",'
        '"scenes":[{"text":"бір-екі қысқа сөйлем","keywords":"Pexels үшін ағылшынша 1-3 сөз"}],'
        '"description":"...","hashtags":["#shorts", "..."]}\n5–8 сахна, барлығы 70–110 сөз.')
    scenes = [s for s in script.get("scenes", []) if s.get("text")][:10]
    if not scenes:
        raise RuntimeError("Сценарий бос шықты")
    v.update({"title": script.get("title") or v["title"], "language": script.get("language", "kk"),
              "scenes": scenes, "description": script.get("description", ""),
              "hashtags": script.get("hashtags", ["#shorts"])})
    office.update_video(v)
    office.say("writer", f"Сценарий дайын: {len(scenes)} сахна")
    office.handoff("writer", "producer", "Сценарий")
    idle("writer")

    # 6. Producer: voice + footage
    v["status"] = "rendering"
    office.update_video(v)
    work_dir = config.WORK / v["id"]
    work_dir.mkdir(parents=True, exist_ok=True)
    voice = media.pick_voice(v["language"], script.get("voice", ""))
    await work("producer", f"Дауыс жазып жатыр ({voice})")
    audios, footages = [], []
    for i, sc in enumerate(scenes):
        a = work_dir / f"a{i}.mp3"
        try:
            await media.tts(sc["text"], voice, a)
        except Exception:
            voice = media.VOICES.get(v["language"], media.VOICES["kk"])[1]
            await media.tts(sc["text"], voice, a)
        audios.append(a)
    office.say("producer", "Дауыс дайын. Кадр іздеп жатыр (Pexels)…")
    office.set_agent("producer", "working", "Pexels-тен кадр іздеп жатыр")
    for i, sc in enumerate(scenes):
        f = work_dir / f"f{i}.mp4"
        ok = await media.pexels_video(sc.get("keywords") or v["title"], f)
        footages.append(f if ok else None)
    found = sum(1 for f in footages if f)
    office.say("producer", f"Кадрлар: {found}/{len(scenes)} табылды"
               + ("" if config.PEXELS_API_KEY else " (Pexels кілті жоқ — градиент фон)"))
    office.handoff("producer", "editor", "Дауыс + кадр")
    idle("producer")

    # 7. Editor
    await work("editor", "Монтаж: кесу, субтитр, 9:16")
    clips = []
    for i, sc in enumerate(scenes):
        office.set_agent("editor", "working", f"Сахна {i + 1}/{len(scenes)} монтажы")
        clips.append(await media.render_scene(work_dir, i, sc["text"], audios[i], footages[i]))
    final = config.OUTPUT / f"{v['id']}.mp4"
    await media.concat(work_dir, clips, final)
    await media.thumbnail(final, config.OUTPUT / f"{v['id']}.jpg")
    v["file"] = final.name
    v["thumb"] = f"{v['id']}.jpg"
    v["duration"] = round(await media.duration(final), 1)
    shutil.rmtree(work_dir, ignore_errors=True)
    office.say("editor", f"Видео дайын: {v['duration']} сек")
    idle("editor")

    # 8. Review
    v["status"] = "review"
    office.update_video(v)
    if config.AUTO_PUBLISH:
        office.handoff("editor", "publisher", "Дайын видео")
        await publish(v)
    else:
        office.handoff("editor", "ceo", "Тексеруге")
        office.say("ceo", f"«{v['title']}» сіздің тексеруіңізді күтіп тұр. Мақұлдасаңыз, жүктейміз.")


# ===================================================================== publishing
async def publish(v: dict) -> None:
    v["status"] = "publishing"
    office.update_video(v)
    file = config.OUTPUT / v["file"]
    caption = f"{v['title']}\n\n{v.get('description', '')}\n\n{' '.join(v.get('hashtags', []))}"
    await work("publisher", f"«{v['title']}» жүктеп жатыр")
    jobs = {
        "youtube": lambda: platforms.youtube_upload(file, v["title"], caption, v.get("hashtags", [])),
        "telegram": lambda: platforms.telegram_send(file, caption),
        "tiktok": lambda: platforms.tiktok_upload(file, caption),
        "instagram": lambda: platforms.instagram_upload(file, caption),
    }
    ok = 0
    for name, job in jobs.items():
        office.set_agent("publisher", "working", f"{name} → жүктеп жатыр")
        try:
            url = await job()
            v["platforms"][name] = {"ok": True, "url": url}
            office.say("publisher", f"{name}: жарияланды ✅ {url}")
            ok += 1
        except platforms.NotConfigured as e:
            v["platforms"][name] = {"ok": False, "skipped": True, "error": str(e)}
        except Exception as e:
            v["platforms"][name] = {"ok": False, "error": str(e)[:300]}
            office.say("publisher", f"{name}: қате — {str(e)[:150]}", "error")
    v["status"] = "published" if ok else "review"
    v["published_at"] = time.time() if ok else None
    if not ok:
        office.say("publisher", "Ешбір платформа баптталмаған немесе бәрі қате берді. "
                                "Видео тексеру күйінде қалды.", "warn")
    office.update_video(v)
    idle("publisher")


# ===================================================================== community + analytics loop
async def community_round() -> None:
    published = [v for v in office.videos if v.get("platforms", {}).get("youtube", {}).get("ok")]
    if not published or not config.YOUTUBE_TOKEN_FILE.exists():
        return
    # analytics
    await work("analyst", "YouTube статистикасын жинап жатыр", 0.3)
    try:
        ids = {platforms.youtube_id(v["platforms"]["youtube"]["url"]): v for v in published[-30:]}
        stats = await platforms.youtube_stats(list(ids))
        for vid, st in stats.items():
            ids[vid]["stats"] = st
        office.save()
        office.emit({"type": "videos", "videos": office.videos[-40:]})
    except Exception as e:
        office.say("analyst", f"Статистика қатесі: {str(e)[:150]}", "error")
    idle("analyst")

    # comments
    answered = {c["id"] for c in office.comments}
    await work("community", "Комменттерді оқып жатыр", 0.3)
    for v in published[-10:]:
        vid = platforms.youtube_id(v["platforms"]["youtube"]["url"])
        try:
            comments = await platforms.youtube_comments(vid)
        except Exception as e:
            office.say("community", f"Коммент оқу қатесі: {str(e)[:150]}", "error")
            break
        for c in comments:
            if c["id"] in answered or c["replies"]:
                continue
            reply = (await llm.chat(ROLE["community"] + " коммент",
                                    f"Видео: {v['title']}\nКоммент ({c['author']}): {c['text']}\n\n"
                                    "Тек жауап мәтінін жаз (1–2 сөйлем). Жауап керек болмаса SKIP деп жаз.",
                                    temperature=0.7)).strip()
            entry = {**c, "video": v["title"], "reply": reply, "sent": False, "t": time.time()}
            if reply and reply.upper() != "SKIP" and config.COMMENT_AUTO_REPLY:
                try:
                    await platforms.youtube_reply(c["id"], reply)
                    entry["sent"] = True
                    office.say("community", f"{c['author']}-ға жауап берілді: {reply[:80]}")
                except Exception as e:
                    entry["error"] = str(e)[:200]
            elif reply.upper() != "SKIP":
                office.say("community", f"Жауап дайындалды (мақұлдауды күтеді): {reply[:80]}")
            office.comments.append(entry)
            answered.add(c["id"])
    office.save()
    office.emit({"type": "comments", "comments": office.comments[-30:]})
    idle("community")


async def send_comment_reply(comment_id: str) -> None:
    c = next((x for x in office.comments if x["id"] == comment_id), None)
    if not c or c.get("sent") or not c.get("reply"):
        return
    await platforms.youtube_reply(comment_id, c["reply"])
    c["sent"] = True
    office.say("community", f"{c['author']}-ға жауап жіберілді")
    office.save()
    office.emit({"type": "comments", "comments": office.comments[-30:]})


async def background_loop() -> None:
    last_video = last_community = 0.0
    while True:
        try:
            if office.autopilot and time.time() - last_video > config.AUTOPILOT_INTERVAL_MIN * 60:
                last_video = time.time()
                await make_video()
            if time.time() - last_community > 15 * 60:
                last_community = time.time()
                await community_round()
        except Exception:
            traceback.print_exc()
        await asyncio.sleep(30)
