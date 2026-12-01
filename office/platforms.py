"""Publishing and comments: Telegram, YouTube (OAuth). TikTok / Instagram are phase 2."""
from __future__ import annotations

import json
import secrets
import time
import urllib.parse
from pathlib import Path

import aiohttp

from . import config

YT_SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl"
_oauth_state = {"value": ""}


class NotConfigured(RuntimeError):
    pass


# ================================================================= Telegram
async def telegram_send(video: Path, caption: str) -> str:
    if not (config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID):
        raise NotConfigured("Telegram баптталмаған")
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendVideo"
    form = aiohttp.FormData()
    form.add_field("chat_id", config.TELEGRAM_CHAT_ID)
    form.add_field("caption", caption[:1000])
    form.add_field("supports_streaming", "true")
    form.add_field("video", video.read_bytes(), filename=video.name, content_type="video/mp4")
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=300)) as s:
        async with s.post(url, data=form) as r:
            data = await r.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram: {data.get('description')}")
    chat = data["result"]["chat"]
    msg_id = data["result"]["message_id"]
    if chat.get("username"):
        return f"https://t.me/{chat['username']}/{msg_id}"
    return f"telegram message {msg_id}"


# ================================================================= YouTube OAuth
def _client() -> dict:
    if not config.YOUTUBE_CLIENT_SECRET_FILE.exists():
        raise NotConfigured("client_secret.json жоқ (README-ді қараңыз)")
    data = json.loads(config.YOUTUBE_CLIENT_SECRET_FILE.read_text(encoding="utf-8"))
    return data.get("installed") or data.get("web") or data


def _redirect() -> str:
    return f"http://localhost:{config.PORT}/oauth2callback"


def youtube_auth_url() -> str:
    c = _client()
    _oauth_state["value"] = secrets.token_urlsafe(16)
    q = {"client_id": c["client_id"], "redirect_uri": _redirect(), "response_type": "code",
         "scope": YT_SCOPES, "access_type": "offline", "prompt": "consent",
         "state": _oauth_state["value"]}
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(q)


async def youtube_finish_auth(code: str, state: str) -> None:
    if not state or state != _oauth_state["value"]:
        raise RuntimeError("OAuth state сәйкес емес — қайтадан көріңіз")
    c = _client()
    body = {"code": code, "client_id": c["client_id"], "client_secret": c["client_secret"],
            "redirect_uri": _redirect(), "grant_type": "authorization_code"}
    async with aiohttp.ClientSession() as s:
        async with s.post("https://oauth2.googleapis.com/token", data=body) as r:
            tok = await r.json()
    if "access_token" not in tok:
        raise RuntimeError(f"Google: {tok}")
    tok["expires_at"] = time.time() + tok.get("expires_in", 3600) - 60
    config.YOUTUBE_TOKEN_FILE.write_text(json.dumps(tok), encoding="utf-8")


async def _yt_token() -> str:
    if not config.YOUTUBE_TOKEN_FILE.exists():
        raise NotConfigured("YouTube қосылмаған")
    tok = json.loads(config.YOUTUBE_TOKEN_FILE.read_text(encoding="utf-8"))
    if tok.get("expires_at", 0) > time.time():
        return tok["access_token"]
    c = _client()
    body = {"client_id": c["client_id"], "client_secret": c["client_secret"],
            "refresh_token": tok["refresh_token"], "grant_type": "refresh_token"}
    async with aiohttp.ClientSession() as s:
        async with s.post("https://oauth2.googleapis.com/token", data=body) as r:
            new = await r.json()
    if "access_token" not in new:
        raise RuntimeError(f"YouTube токенін жаңарту сәтсіз: {new}")
    tok.update(new)
    tok["expires_at"] = time.time() + new.get("expires_in", 3600) - 60
    config.YOUTUBE_TOKEN_FILE.write_text(json.dumps(tok), encoding="utf-8")
    return tok["access_token"]


async def _yt(method: str, path: str, **kw):
    token = await _yt_token()
    headers = kw.pop("headers", {})
    headers["Authorization"] = f"Bearer {token}"
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120)) as s:
        async with s.request(method, f"https://www.googleapis.com/youtube/v3/{path}",
                             headers=headers, **kw) as r:
            data = await r.json(content_type=None)
            if r.status >= 300:
                raise RuntimeError(f"YouTube {r.status}: {str(data)[:300]}")
            return data


# ================================================================= YouTube actions
async def youtube_upload(video: Path, title: str, description: str, tags: list[str]) -> str:
    token = await _yt_token()
    title = title if "#shorts" in title.lower() else f"{title} #shorts"
    meta = {
        "snippet": {"title": title[:100], "description": description[:4900],
                    "tags": [t.lstrip("#") for t in tags][:15], "categoryId": "22"},
        "status": {"privacyStatus": config.YOUTUBE_PRIVACY, "selfDeclaredMadeForKids": False},
    }
    size = video.stat().st_size
    url = ("https://www.googleapis.com/upload/youtube/v3/videos"
           "?uploadType=resumable&part=snippet,status")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=900)) as s:
        async with s.post(url, headers=headers, data=json.dumps(meta)) as r:
            if r.status != 200:
                raise RuntimeError(f"YouTube upload init {r.status}: {(await r.text())[:300]}")
            location = r.headers["Location"]
        async with s.put(location, data=video.read_bytes(),
                         headers={"Content-Type": "video/mp4"}) as r:
            data = await r.json(content_type=None)
            if r.status >= 300:
                raise RuntimeError(f"YouTube upload {r.status}: {str(data)[:300]}")
    return f"https://youtube.com/shorts/{data['id']}"


def youtube_id(url: str) -> str:
    return url.rstrip("/").split("/")[-1] if url else ""


async def youtube_comments(video_id: str) -> list[dict]:
    data = await _yt("GET", "commentThreads", params={
        "part": "snippet", "videoId": video_id, "maxResults": "30", "order": "time"})
    out = []
    for item in data.get("items", []):
        top = item["snippet"]["topLevelComment"]["snippet"]
        out.append({"id": item["snippet"]["topLevelComment"]["id"], "author": top.get("authorDisplayName", ""),
                    "text": top.get("textOriginal", ""), "replies": item["snippet"].get("totalReplyCount", 0)})
    return out


async def youtube_reply(parent_id: str, text: str) -> None:
    await _yt("POST", "comments", params={"part": "snippet"},
              json={"snippet": {"parentId": parent_id, "textOriginal": text[:900]}})


async def youtube_stats(video_ids: list[str]) -> dict[str, dict]:
    if not video_ids:
        return {}
    data = await _yt("GET", "videos", params={"part": "statistics", "id": ",".join(video_ids[:50])})
    return {i["id"]: i.get("statistics", {}) for i in data.get("items", [])}


# ================================================================= phase 2
async def tiktok_upload(*_a, **_k) -> str:
    raise NotConfigured("TikTok — 2-кезең (Content Posting API рұқсаты керек)")


async def instagram_upload(*_a, **_k) -> str:
    raise NotConfigured("Instagram — 2-кезең (Graph API, Business аккаунт керек)")
