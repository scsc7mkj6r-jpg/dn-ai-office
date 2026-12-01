"""DN AI Office — start with:  .venv\\Scripts\\python server.py   then open http://localhost:8765"""
from __future__ import annotations

import asyncio
import json
import sys
import webbrowser

from aiohttp import web, WSMsgType

from office import agents, config, platforms
from office.state import office

WEB = config.ROOT / "web"
routes = web.RouteTableDef()


def _bg(coro) -> None:
    task = asyncio.ensure_future(coro)
    task.add_done_callback(lambda t: t.exception() and print("task error:", t.exception()))


@routes.get("/")
async def index(_):
    return web.FileResponse(WEB / "index.html")


@routes.get("/api/state")
async def state(_):
    return web.json_response(office.snapshot())


@routes.get("/ws")
async def ws(request):
    sock = web.WebSocketResponse(heartbeat=30)
    await sock.prepare(request)
    await sock.send_json({"type": "snapshot", "state": office.snapshot()})

    async def push(event):
        if not sock.closed:
            await sock.send_json(event)

    office.subscribe(push)
    try:
        async for msg in sock:
            if msg.type == WSMsgType.ERROR:
                break
    finally:
        office.unsubscribe(push)
    return sock


@routes.post("/api/run")
async def run(_):
    _bg(agents.make_video())
    return web.json_response({"ok": True})


@routes.post("/api/autopilot")
async def autopilot(request):
    body = await request.json()
    office.autopilot = bool(body.get("on"))
    office.say("ceo", "Автопилот қосылды 🚀" if office.autopilot else "Автопилот өшірілді")
    office.emit({"type": "snapshot", "state": office.snapshot()})
    return web.json_response({"ok": True})


@routes.post("/api/goal")
async def goal(request):
    body = await request.json()
    office.goal = (body.get("goal") or office.goal)[:300]
    office.boss_note = (body.get("note") or "")[:600]
    office.save()
    office.say("ceo", f"Жаңа нұсқау қабылданды: {office.boss_note or office.goal}")
    office.emit({"type": "snapshot", "state": office.snapshot()})
    return web.json_response({"ok": True})


@routes.post("/api/videos/{vid}/{action}")
async def video_action(request):
    v = office.find_video(request.match_info["vid"])
    action = request.match_info["action"]
    if not v:
        raise web.HTTPNotFound()
    if action == "approve" and v["status"] == "review":
        office.say("ceo", f"«{v['title']}» мақұлданды → жүктеуге")
        office.handoff("ceo", "publisher", "Мақұлданды")
        _bg(agents.publish(v))
    elif action == "reject":
        v["status"] = "rejected"
        office.update_video(v)
        office.say("ceo", f"«{v['title']}» қабылданбады")
    return web.json_response({"ok": True})


@routes.post("/api/comments/{cid}/send")
async def comment_send(request):
    _bg(agents.send_comment_reply(request.match_info["cid"]))
    return web.json_response({"ok": True})


@routes.post("/api/community")
async def community_now(_):
    _bg(agents.community_round())
    return web.json_response({"ok": True})


@routes.get("/auth/youtube")
async def youtube_auth(_):
    try:
        raise web.HTTPFound(platforms.youtube_auth_url())
    except platforms.NotConfigured as e:
        return web.Response(text=f"YouTube: {e}", content_type="text/plain", charset="utf-8")


@routes.get("/oauth2callback")
async def oauth_cb(request):
    try:
        await platforms.youtube_finish_auth(request.query.get("code", ""), request.query.get("state", ""))
    except Exception as e:
        return web.Response(text=f"Қате: {e}", content_type="text/plain", charset="utf-8")
    office.say("publisher", "YouTube аккаунты қосылды ✅")
    office.emit({"type": "snapshot", "state": office.snapshot()})
    raise web.HTTPFound("/")


async def on_start(app):
    app["loop_task"] = asyncio.ensure_future(agents.background_loop())


def main():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
    app = web.Application()
    app.add_routes(routes)
    app.router.add_static("/media/", config.OUTPUT)
    app.router.add_static("/static/", WEB)
    app.on_startup.append(on_start)
    url = f"http://localhost:{config.PORT}"
    print(f"\n  🏢 DN AI Office іске қосылды: {url}\n")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    web.run_app(app, host="127.0.0.1", port=config.PORT, print=None)


if __name__ == "__main__":
    main()
