"""Exercise real HTTP and WebSocket transports against loopback fixtures only."""

import asyncio
import unittest
from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import TestServer

from sakura import checks
from sakura.config import Settings


class CheckTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.requests = []
        self.actions = []
        self.routes = {}
        app = web.Application()
        app.router.add_route("*", "/{path:.*}", self.route)
        self.server = await self.enterAsyncContext(TestServer(app))
        self.enterContext(
            patch.object(checks, "_MODELS", str(self.server.make_url("/models/")))
        )
        self.enterContext(patch.object(checks, "_DISCORD", str(self.server.make_url("/me"))))
        self.cfg = Settings(
            key="fake-key",
            model="sample",
            discord_token="fake-discord",
            onebot_url=f"ws://127.0.0.1:{self.server.port}/",
            onebot_token="fake-onebot",
        )

    async def route(self, request):
        self.requests.append(
            (request.method, request.path, request.headers.get("Authorization"))
        )
        return await self.routes[request.path](request)

    async def test_read_only_and_private(self):
        async def model(request):
            return web.json_response({"id": "sample", "owner": "secret"})

        async def discord(request):
            return web.json_response({"id": "7", "bot": True, "username": "secret"})

        async def bridge(request):
            ws = web.WebSocketResponse()
            await ws.prepare(request)
            action = await ws.receive_json()
            self.actions.append(action)
            await ws.send_json([{"status": "failed"}])
            await ws.send_json(
                {
                    "post_type": "message",
                    "message": [{"type": "text", "data": {"text": "private"}}],
                }
            )
            await ws.send_json({"status": "failed", "echo": "unrelated"})
            await ws.send_json(
                {
                    "status": "ok",
                    "retcode": 0,
                    "echo": action["echo"],
                    "data": {"user_id": 1, "nickname": "secret"},
                }
            )
            await ws.close()
            return ws

        self.routes = {"/models/sample": model, "/me": discord, "/": bridge}
        result = await checks.verify(self.cfg)
        self.assertEqual(result, {"openai": "ok", "discord": "ok", "qq": "ok"})
        self.assertCountEqual(
            self.requests,
            [
                ("GET", "/models/sample", "Bearer fake-key"),
                ("GET", "/me", "Bot fake-discord"),
                ("GET", "/", "Bearer fake-onebot"),
            ],
        )
        self.assertEqual(len(self.actions), 1)
        self.assertTrue(self.actions[0].pop("echo"))
        self.assertEqual(self.actions, [{"action": "get_login_info", "params": {}}])

    async def test_reject_redirects_for_http_and_websocket(self):
        async def redirect(request):
            raise web.HTTPFound("/forbidden")

        self.routes = dict.fromkeys(["/models/sample", "/me", "/"], redirect)
        result = await checks.verify(self.cfg)
        self.assertEqual(set(result.values()), {"unavailable"})
        self.assertEqual(len(self.requests), 3)
        self.assertFalse(any(path == "/forbidden" for _, path, _ in self.requests))

    async def test_classify_denied_permission_without_error_bodies(self):
        async def denied(request):
            return web.Response(status=403, text="never disclose")

        async def missing(request):
            return web.Response(status=404, text="never disclose")

        self.routes = {"/models/sample": missing, "/me": denied, "/": denied}
        self.assertEqual(
            await checks.verify(self.cfg), {"openai": "model", "discord": "auth", "qq": "auth"}
        )

    async def test_skip_missing_services_and_reject_invalid_input(self):
        self.assertEqual(set((await checks.verify(Settings())).values()), {"skipped"})
        cfg = Settings(
            key="fake",
            model="../me",
            onebot_url="ws://example.invalid:8080/",
            onebot_token="fake",
        )
        self.assertEqual(
            await checks.verify(cfg),
            {"openai": "model", "discord": "skipped", "qq": "unavailable"},
        )
        self.assertFalse(self.requests)

    async def test_one_timeout_does_not_hide_success(self):
        hold = asyncio.Event()

        async def wait(request):
            await hold.wait()
            return web.Response()

        async def model(request):
            return web.json_response({"id": "sample"})

        self.routes = {"/models/sample": model, "/me": wait, "/": wait}
        try:
            with patch.object(checks, "_DEADLINE", 0.35):
                result = await asyncio.wait_for(checks.verify(self.cfg), timeout=2)
        finally:
            hold.set()
        self.assertEqual(result, {"openai": "ok", "discord": "timeout", "qq": "timeout"})
