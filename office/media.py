"""Free media tools: Google Trends, edge-tts voice, Pexels footage, ffmpeg editing."""
from __future__ import annotations

import asyncio
import html
import os
import re
import shutil
import textwrap
from pathlib import Path

import aiohttp

from . import config

VOICES = {
    "kk": ("kk-KZ-AigulNeural", "kk-KZ-DauletNeural"),
    "ru": ("ru-RU-SvetlanaNeural", "ru-RU-DmitryNeural"),
    "en": ("en-US-AriaNeural", "en-US-GuyNeural"),
}


def _find_tool(name: str, configured: str) -> str:
    if configured and configured != name and Path(configured).exists():
        return configured
    found = shutil.which(name)
    if found:
        return found
    links = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links" / f"{name}.exe"
    if links.exists():
        return str(links)
    raise RuntimeError(f"{name} табылмады. Орнату: winget install Gyan.FFmpeg")


def ffmpeg() -> str:
    return _find_tool("ffmpeg", config.FFMPEG)


def ffprobe() -> str:
    return _find_tool("ffprobe", config.FFPROBE)


# ---------------------------------------------------------------- trends
async def google_trends(geo: str) -> list[str]:
    url = f"https://trends.google.com/trending/rss?geo={geo}"
    try:
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.get(url, headers={"User-Agent": "Mozilla/5.0"}) as r:
                xml = await r.text()
    except Exception:
        return []
    titles = re.findall(r"<item>\s*<title>(.*?)</title>", xml, flags=re.S)
    return [html.unescape(t).strip() for t in titles][:20]


# ---------------------------------------------------------------- voice
async def tts(text: str, voice: str, out: Path) -> None:
    import edge_tts  # imported lazily so the server starts even without it

    await edge_tts.Communicate(text, voice, rate="+8%").save(str(out))


def pick_voice(language: str, requested: str = "") -> str:
    if requested and re.match(r"^[a-z]{2}-[A-Z]{2}-\w+Neural$", requested):
        return requested
    return VOICES.get(language, VOICES["kk"])[0]


# ---------------------------------------------------------------- footage
async def pexels_video(query: str, out: Path) -> bool:
    if not config.PEXELS_API_KEY:
        return False
    params = {"query": query, "orientation": "portrait", "per_page": "8", "size": "medium"}
    headers = {"Authorization": config.PEXELS_API_KEY}
    try:
        timeout = aiohttp.ClientTimeout(total=90)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.get("https://api.pexels.com/videos/search", params=params, headers=headers) as r:
                if r.status != 200:
                    return False
                data = await r.json()
            best = None
            for video in data.get("videos", []):
                for f in video.get("video_files", []):
                    w, h = f.get("width") or 0, f.get("height") or 0
                    if h > w and 700 <= w <= 1440 and f.get("link"):
                        score = abs(w - 1080)
                        if best is None or score < best[0]:
                            best = (score, f["link"])
                if best:
                    break
            if not best:
                return False
            async with s.get(best[1]) as r:
                if r.status != 200:
                    return False
                out.write_bytes(await r.read())
        return out.stat().st_size > 10_000
    except Exception:
        return False


# ---------------------------------------------------------------- ffmpeg
async def run(cmd: list[str], cwd: Path) -> str:
    proc = await asyncio.create_subprocess_exec(
        *cmd, cwd=str(cwd), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    out, err = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(err.decode("utf-8", "ignore")[-600:])
    return out.decode("utf-8", "ignore")


async def duration(path: Path) -> float:
    out = await run([ffprobe(), "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=nw=1:nk=1", str(path)], path.parent)
    return float(out.strip() or 0)


GRADIENTS = [("0x0f2027", "0x2c5364"), ("0x41295a", "0x2f0743"), ("0x134e5e", "0x71b280"),
             ("0x232526", "0x414345"), ("0x3a1c71", "0xd76d77")]


def _font(work: Path) -> str:
    for name in ("arialbd.ttf", "arial.ttf", "segoeuib.ttf"):
        src = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / name
        if src.exists():
            shutil.copy(src, work / "font.ttf")
            return "font.ttf"
    raise RuntimeError("Қаріп табылмады (Arial)")


async def render_scene(work: Path, idx: int, text: str, audio: Path, footage: Path | None) -> Path:
    """One 1080x1920 clip: footage (or gradient) + voice + burned-in subtitle."""
    font = (work / "font.ttf").name if (work / "font.ttf").exists() else _font(work)
    dur = await duration(audio) + 0.25
    wrapped = "\n".join(textwrap.wrap(text, width=22)) or " "
    (work / f"s{idx}.txt").write_text(wrapped, encoding="utf-8", newline="\n")  # \r\n shows as blank lines
    out = work / f"scene{idx}.mp4"
    if footage and footage.exists():
        video_in = ["-stream_loop", "-1", "-i", footage.name]
    else:
        c0, c1 = GRADIENTS[idx % len(GRADIENTS)]
        video_in = ["-f", "lavfi", "-i", f"gradients=s=1080x1920:c0={c0}:c1={c1}:speed=0.015:r=30"]
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,"
          f"drawtext=fontfile={font}:textfile=s{idx}.txt:fontsize=66:fontcolor=white:"
          "borderw=6:bordercolor=black@0.85:line_spacing=14:text_align=C:"
          "x=(w-text_w)/2:y=h*0.60-text_h/2")
    cmd = [ffmpeg(), "-y", *video_in, "-i", audio.name, "-t", f"{dur:.2f}",
           "-map", "0:v:0", "-map", "1:a:0", "-vf", vf,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", "-af", "apad",
           out.name]
    await run(cmd, work)
    return out


async def concat(work: Path, scenes: list[Path], out: Path) -> Path:
    listing = work / "list.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in scenes), encoding="utf-8")
    music = _music()
    tmp = work / "joined.mp4"
    await run([ffmpeg(), "-y", "-f", "concat", "-safe", "0", "-i", listing.name, "-c", "copy", tmp.name], work)
    if music:
        await run([ffmpeg(), "-y", "-i", tmp.name, "-stream_loop", "-1", "-i", str(music),
                   "-filter_complex", "[1:a]volume=0.12[m];[0:a][m]amix=inputs=2:duration=first[a]",
                   "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                   str(out)], work)
    else:
        shutil.copy(tmp, out)
    return out


def _music() -> Path | None:
    """Optional background music: put royalty-free .mp3 files in assets/music/."""
    folder = config.ROOT / "assets" / "music"
    tracks = sorted(folder.glob("*.mp3")) if folder.exists() else []
    if not tracks:
        return None
    import random

    return random.choice(tracks)


async def thumbnail(video: Path, out: Path) -> None:
    await run([ffmpeg(), "-y", "-ss", "1", "-i", str(video), "-frames:v", "1",
               "-vf", "scale=360:-1", str(out)], video.parent)
