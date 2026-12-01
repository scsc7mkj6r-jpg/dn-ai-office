"""Shared office state: agents, videos, log. Saved to data/state.json and pushed to the 3D UI."""
from __future__ import annotations

import asyncio
import json
import time
import uuid
from typing import Any, Callable

from . import config

STATE_FILE = config.DATA / "state.json"

AGENTS = {
    "ceo":       {"name": "Бастық",          "role": "CEO: мақсат пен стратегия",        "emoji": "👔", "color": "#f5b041"},
    "manager":   {"name": "Менеджер",        "role": "Тапсырмаларды бөледі",             "emoji": "📋", "color": "#5dade2"},
    "scout":     {"name": "Идея іздеуші",    "role": "Трендтер мен идеялар",             "emoji": "💡", "color": "#f4d03f"},
    "analyst":   {"name": "Аналитик",        "role": "Идея мен нәтижені талдайды",       "emoji": "📊", "color": "#af7ac5"},
    "writer":    {"name": "Сценарист",       "role": "Мәтін, тақырып, хэштег",           "emoji": "✍️", "color": "#58d68d"},
    "producer":  {"name": "Видео жасаушы",   "role": "Дауыс пен кадрлар",                "emoji": "🎬", "color": "#ec7063"},
    "editor":    {"name": "Монтажшы",        "role": "ffmpeg монтаж, субтитр",           "emoji": "✂️", "color": "#48c9b0"},
    "publisher": {"name": "Жүктеуші",        "role": "YouTube, TikTok, Insta, Telegram", "emoji": "📤", "color": "#eb984e"},
    "community": {"name": "Коммент менеджер", "role": "Комменттерге жауап",              "emoji": "💬", "color": "#85c1e9"},
}


class Office:
    def __init__(self) -> None:
        self.agents: dict[str, dict[str, Any]] = {
            k: {**v, "id": k, "status": "idle", "task": "Демалып отыр"} for k, v in AGENTS.items()
        }
        self.videos: list[dict[str, Any]] = []
        self.log: list[dict[str, Any]] = []
        self.handoffs: list[dict[str, Any]] = []
        self.goal = "Әлеуметтік желіде аудитория жинап, табыс табу"
        self.boss_note = ""
        self.autopilot = False
        self.comments: list[dict[str, Any]] = []
        self._listeners: list[Callable[[dict], Any]] = []
        self._load()

    # ---------- persistence ----------
    def _load(self) -> None:
        if not STATE_FILE.exists():
            return
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        self.videos = data.get("videos", [])
        self.log = data.get("log", [])[-300:]
        self.goal = data.get("goal", self.goal)
        self.boss_note = data.get("boss_note", "")
        self.comments = data.get("comments", [])[-200:]
        for v in self.videos:  # a restart interrupts any unfinished work
            if v["status"] in ("idea", "script", "rendering", "publishing"):
                v["status"] = "failed"
                v["error"] = "Сервер қайта қосылды"

    def save(self) -> None:
        data = {"videos": self.videos, "log": self.log[-300:], "goal": self.goal,
                "boss_note": self.boss_note, "comments": self.comments[-200:]}
        tmp = STATE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(STATE_FILE)

    # ---------- live updates ----------
    def subscribe(self, fn: Callable[[dict], Any]) -> None:
        self._listeners.append(fn)

    def unsubscribe(self, fn: Callable[[dict], Any]) -> None:
        if fn in self._listeners:
            self._listeners.remove(fn)

    def emit(self, event: dict) -> None:
        for fn in list(self._listeners):
            try:
                res = fn(event)
                if asyncio.iscoroutine(res):
                    asyncio.ensure_future(res)
            except Exception:  # a broken socket must not stop the office
                pass

    def snapshot(self) -> dict:
        return {
            "agents": self.agents,
            "videos": self.videos[-40:],
            "log": self.log[-80:],
            "goal": self.goal,
            "boss_note": self.boss_note,
            "autopilot": self.autopilot,
            "comments": self.comments[-30:],
            "config": config.status(),
        }

    # ---------- helpers agents use ----------
    def say(self, agent: str, msg: str, level: str = "info") -> None:
        entry = {"t": time.time(), "agent": agent, "msg": msg, "level": level}
        self.log.append(entry)
        self.log = self.log[-300:]
        self.emit({"type": "log", "entry": entry})

    def set_agent(self, agent: str, status: str, task: str = "") -> None:
        a = self.agents[agent]
        a["status"] = status
        a["task"] = task or ("Демалып отыр" if status == "idle" else a["task"])
        self.emit({"type": "agent", "agent": a})

    def handoff(self, src: str, dst: str, label: str) -> None:
        self.emit({"type": "handoff", "from": src, "to": dst, "label": label})

    def new_video(self) -> dict:
        v = {"id": uuid.uuid4().hex[:8], "status": "idea", "created": time.time(),
             "title": "Жаңа видео", "platforms": {}}
        self.videos.append(v)
        self.update_video(v)
        return v

    def update_video(self, v: dict) -> None:
        self.save()
        self.emit({"type": "video", "video": v})

    def find_video(self, vid: str) -> dict | None:
        return next((v for v in self.videos if v["id"] == vid), None)


office = Office()
