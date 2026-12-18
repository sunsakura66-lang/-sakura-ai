"""Single-user control panel, bound to a fresh IPv4 loopback port."""

import asyncio
import json
import os
import secrets
import socket
import tempfile
import time
import webbrowser
from contextlib import suppress
from pathlib import Path

from aiohttp import web
from dotenv import dotenv_values, set_key

from .config import Settings, validate_onebot_url
from .core import Message, Reply, Sakura
from .memory import Memory

WEB = Path(__file__).parent / "web"
SECRETS = {"OPENAI_API_KEY", "DISCORD_TOKEN", "ONEBOT_TOKEN"}
DEFAULTS = {
    "SAKURA_MODEL": Settings.model,
    "SAKURA_AUDIO_MODEL": Settings.audio_model,
    "SAKURA_VOICE": Settings.voice,
    "ENABLE_IMAGES": "0",
    "ENABLE_VOICE": "0",
    "SAKURA_PERSONA": "",
    "DISCORD_USER_IDS": "",
    "DISCORD_CHANNEL_IDS": "",
    "ONEBOT_URL": "",
    "QQ_USER_IDS": "",
    "QQ_GROUP_IDS": "",
}
KEYS = set(DEFAULTS) | SECRETS
SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": (
        "default-src 'self'; object-src 'none'; base-uri 'none'; "
        "frame-ancestors 'none'; form-action 'none'; connect-src 'self'"
    ),
}


def config_values(path):
    values = dotenv_values(path, interpolate=False) if path.is_file() else {}
    return {**values, **os.environ}


def view_config(env):
    values = {k: env.get(k) or default for k, default in DEFAULTS.items()}
    # A manually edited URL may contain a token. Only echo valid local destinations.
    if values["ONEBOT_URL"]:
        try:
            validate_onebot_url(values["ONEBOT_URL"])
        except ValueError:
            values["ONEBOT_URL"] = ""
    return {
        "values": values,
        "saved": {k: bool(env.get(k)) for k in SECRETS},
        "locked": sorted(KEYS.intersection(os.environ)),
    }


def write_changes(path, changes):
    """Keep comments, non-panel settings and unchanged credentials intact."""
    if not isinstance(changes, dict) or changes.keys() - KEYS:
        raise ValueError("fields")
    if changes.keys() & os.environ.keys():
        raise ValueError("locked")
    if any(
        not isinstance(v, str) or len(v) > 2048 or any(c in v for c in "\n\r\0")
        for v in changes.values()
    ):
        raise ValueError("format")
    if path.is_symlink():
        raise ValueError("symlink")
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".env.")
    os.close(fd)
    try:
        if path.exists():
            Path(tmp).write_bytes(path.read_bytes())
        for k, v in changes.items():
            set_key(tmp, k, v.strip())
        env = config_values(Path(tmp))
        if any(env.get(k) != v.strip() for k, v in changes.items()):
            raise ValueError("format")
        Settings.load(env)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


async def rehearsal():
    """Exercise the actual memory model with synthetic actors and no remote API."""

    class Local:
        async def ask(self, prompt, history, notes, image_url, voice):
            return Reply(", ".join(notes) or "—")

    cfg = Settings(discord_users={"1"}, qq_users={"2"}, groups={"3"})
    db = Memory()
    engine = Sakura(cfg, db, Local())

    async def say(platform, command, room=None):
        result = await engine.handle(
            Message(platform, "1" if platform == "discord" else "2", room, command)
        )
        return result.text

    try:
        await say("discord", "!remember matcha")
        before = await say("qq", "!memory")
        token = (await say("discord", "!link")).split("!link ")[1].split()[0]
        await say("qq", "!link " + token)
        paired = await say("qq", "!memory")
        group = await say("qq", "!s test", "3")
        await say("discord", "!unlink")
        after = await say("qq", "!memory")
        return {
            "before": "matcha" in before,
            "paired": "matcha" in paired,
            "group": "matcha" in group,
            "after": "matcha" in after,
        }
    finally:
        db.close()


class Panel:
    def __init__(self, path, serve):
        self.path = path
        self.serve = serve
        self.done = asyncio.Event()
        self.task = None
        self.started = 0
        self.error = False
        self.counts = {"discord": 0, "qq": 0}
        self.platforms = {"discord": "offline", "qq": "offline"}
        self.lock = asyncio.Lock()

    @property
    def running(self):
        return self.task is not None and not self.task.done()

    def status(self, platform, state):
        self.platforms[platform] = state

    def count(self, platform):
        self.counts[platform] += 1

    def state(self):
        env = config_values(self.path)
        try:
            Settings.load(env)
            configured = True
        except ValueError:
            configured = False
        return {
            **view_config(env),
            "configured": configured,
            "running": self.running,
            "platforms": self.platforms,
            "error": self.error,
            "uptime": int(time.monotonic() - self.started) if self.running else 0,
            "counts": self.counts,
        }

    async def worker(self, cfg):
        try:
            await self.serve(cfg, self.status, self.count)
        except Exception:  # noqa: BLE001 - never expose transport details to the web app
            self.error = True
        finally:
            for platform in self.platforms:
                self.status(platform, "offline")

    async def stop(self):
        if self.running:
            self.task.cancel()
            with suppress(asyncio.CancelledError):
                await self.task
        self.task = None

    async def perform(self, action, data):
        from .checks import verify

        if action == "demo":
            return await rehearsal()
        async with self.lock:
            if action == "quit":
                self.done.set()
                return {"ok": True}
            if action == "stop":
                await self.stop()
            elif self.running:
                raise ValueError("running")
            elif action == "save":
                write_changes(self.path, data)
                self.error = False
            elif action == "verify":
                return await verify(Settings.load(config_values(self.path)))
            elif action == "start":
                cfg = Settings.load(config_values(self.path))
                self.error = False
                self.started = time.monotonic()
                self.counts = dict.fromkeys(self.counts, 0)
                self.task = asyncio.create_task(self.worker(cfg))
            else:
                raise ValueError("action")
            return self.state()


def application(panel, token, host):
    @web.middleware
    async def protect(request, handler):
        if request.headers.get("Host") != host:
            raise web.HTTPForbidden()
        if request.path.startswith("/api/"):
            supplied = request.headers.get("Authorization", "")
            origin = request.headers.get("Origin")
            if (
                not supplied.isascii()
                or not secrets.compare_digest(supplied, "Bearer " + token)
                or (origin is not None and origin != "http://" + host)
                or (request.method == "POST" and not origin)
            ):
                raise web.HTTPForbidden()
        result = await handler(request)
        result.headers.update(SECURITY_HEADERS)
        return result

    async def asset(request):
        filename = request.path.lstrip("/") or "index.html"
        if filename not in {"index.html", "app.css", "app.js", "sakura.png"}:
            raise web.HTTPNotFound()
        return web.FileResponse(WEB / filename)

    async def state(request):
        return web.json_response(panel.state())

    async def execute(request):
        if request.content_type != "application/json":
            raise web.HTTPUnsupportedMediaType()
        try:
            data = await request.json(loads=json.loads)
            if not isinstance(data, dict):
                raise ValueError("format")
            return web.json_response(await panel.perform(request.match_info["action"], data))
        except (ValueError, UnicodeError) as err:
            # Only return known validation hints, never user-provided strings.
            message = str(err)
            known = next((k for k in sorted(KEYS) if k in message), None)
            if message in {"locked", "running", "format", "symlink"}:
                known = message
            return web.json_response({"error": known or "invalid"}, status=400)
        except OSError:
            return web.json_response({"error": "storage"}, status=500)

    app = web.Application(middlewares=[protect], client_max_size=64 * 1024)
    app.router.add_get("/api/state", state)
    app.router.add_post("/api/{action}", execute)
    app.router.add_get("/", asset)
    app.router.add_get("/{file}", asset)
    return app


async def launch(no_browser=False):
    from .__main__ import serve

    panel = Panel(Path.cwd() / ".env", serve)
    token = secrets.token_urlsafe(32)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        host = "127.0.0.1:" + str(sock.getsockname()[1])
        runner = web.AppRunner(application(panel, token, host), access_log=None)
        await runner.setup()
        try:
            await web.SockSite(runner, sock).start()
            url = f"http://{host}/#{token}"
            if no_browser or not await asyncio.to_thread(webbrowser.open, url):
                print("Sakura panel: " + url, flush=True)
            else:
                print(
                    "Sakura AI is running. Keep this window open. Press Ctrl+C to exit.",
                    flush=True,
                )
            await panel.done.wait()
        finally:
            await runner.cleanup()
            await panel.stop()
