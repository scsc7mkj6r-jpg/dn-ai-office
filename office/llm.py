"""AI brain: any OpenAI-compatible chat endpoint (freellmapi, Groq, Gemini, OpenRouter...).

Several providers can be listed in .env; when one fails or hits its free limit the next is tried.
With no provider configured, a built-in demo brain answers so the office still runs.
"""
from __future__ import annotations

import json
import random
import re

import aiohttp

from . import config


class LLMError(RuntimeError):
    pass


async def chat(system: str, user: str, *, json_mode: bool = False, temperature: float = 0.8) -> str:
    if not config.LLM_PROVIDERS:
        return _demo(system, user, json_mode)
    errors = []
    for p in config.LLM_PROVIDERS:
        body = {
            "model": p["model"] or "auto",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": temperature,
        }
        headers = {"Content-Type": "application/json"}
        if p["api_key"]:
            headers["Authorization"] = f"Bearer {p['api_key']}"
        try:
            timeout = aiohttp.ClientTimeout(total=120)
            async with aiohttp.ClientSession(timeout=timeout) as s:
                async with s.post(f"{p['base_url']}/chat/completions", json=body, headers=headers) as r:
                    text = await r.text()
                    if r.status != 200:
                        raise LLMError(f"{r.status}: {text[:200]}")
                    data = json.loads(text)
                    return data["choices"][0]["message"]["content"] or ""
        except Exception as e:  # try the next provider
            errors.append(f"{p['base_url']} → {e}")
    raise LLMError("Барлық LLM провайдерлері жауап бермеді: " + " | ".join(errors))


async def chat_json(system: str, user: str, temperature: float = 0.8) -> dict | list:
    sys = system + "\n\nЖауапты ТЕК жарамды JSON түрінде бер, басқа мәтінсіз, ```-сыз."
    last = ""
    for _ in range(3):
        last = await chat(sys, user, json_mode=True, temperature=temperature)
        parsed = extract_json(last)
        if parsed is not None:
            return parsed
    raise LLMError("LLM жарамды JSON қайтармады: " + last[:200])


def extract_json(text: str):
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for open_c, close_c in (("{", "}"), ("[", "]")):
        start, end = text.find(open_c), text.rfind(close_c)
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                continue
    return None


# ---------------------------------------------------------------------------
# Demo brain: used only when no LLM is configured, so the whole pipeline can be tried.
# ---------------------------------------------------------------------------
_DEMO_TOPICS = [
    ("Ғарыш туралы 5 таңғаларлық факт", ["space", "galaxy", "stars", "planet", "astronaut"]),
    ("Миллионерлердің таңғы әдеттері", ["morning", "coffee", "city", "office", "success"]),
    ("Мұхит түбіндегі құпиялар", ["ocean", "underwater", "fish", "deep sea", "waves"]),
    ("Жасанды интеллект әлемді қалай өзгертеді", ["technology", "robot", "computer", "future", "code"]),
]


def _demo(system: str, user: str, json_mode: bool) -> str:
    title, kws = next(((t, k) for t, k in _DEMO_TOPICS if t in user), random.choice(_DEMO_TOPICS))
    s = system.lower()
    if "идея" in s and "ideas" in s:
        return json.dumps({"ideas": [
            {"title": t, "angle": "Қысқа, қызықты фактілер", "language": "kk", "why": "Демо режим"}
            for t, _ in _DEMO_TOPICS]}, ensure_ascii=False)
    if "аналитик" in s and "choice" in s:
        return json.dumps({"choice": 0, "reason": "Демо режим: бірінші идея таңдалды"}, ensure_ascii=False)
    if "сценарист" in s:
        lines = [
            "Сен мұны білмейтін шығарсың!",
            f"{title}: бүгін ең қызықтысын айтамын.",
            "Бірінші: әлем біз ойлағаннан әлдеқайда үлкен.",
            "Екінші: әр күн жаңа жаңалық әкеледі.",
            "Ұнаса, жазылып қой, ертең жалғасы бар!",
        ]
        return json.dumps({
            "title": title, "language": "kk", "voice": "kk-KZ-AigulNeural",
            "scenes": [{"text": t, "keywords": kws[i % len(kws)]} for i, t in enumerate(lines)],
            "description": f"{title}. Демо видео — DN AI Office.",
            "hashtags": ["#shorts", "#факт", "#қазақша"],
        }, ensure_ascii=False)
    if "коммент" in s:
        return "Рахмет пікіріңізге! 🙌 Келесі видеоны да өткізіп алмаңыз."
    if "бастық" in s or "ceo" in s:
        return "Бүгінгі мақсат: қысқа, қызықты факт-видеолармен көрермен жинау. Сапа — бірінші орында."
    return "Түсіндім, орындаймын."
