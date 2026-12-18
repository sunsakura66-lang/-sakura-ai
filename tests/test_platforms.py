import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestServer

from sakura.config import Settings
from sakura.core import Message, Reply, Sakura
from sakura.discord_bot import DiscordBot, parse_message
from sakura.memory import Memory
from sakura.onebot import actions, listen, parse_event
from sakura.provider import OpenAI, check_url, image_data


class ConfigTests(unittest.TestCase):
    def test_restrict_tokens_and_destinations(self):
        env = {"OPENAI_API_KEY": "fake-secret", "ONEBOT_TOKEN": "private", "QQ_USER_IDS": "1"}
        for url in [
            "ws://example.org:3000",
            "ws://127.0.0.1:3000/?access_token=secret",
            "ws://127.0.0.1",
        ]:
            with self.assertRaises(ValueError):
                Settings.load(dict(env, ONEBOT_URL=url))
        cfg = Settings.load(dict(env, ONEBOT_URL="ws://127.0.0.1:3000/"))
        self.assertNotIn("fake-secret", repr(cfg))
        self.assertNotIn("private", repr(cfg))
        with self.assertRaises(ValueError):
            Settings.load({"OPENAI_API_KEY": "test", "DISCORD_TOKEN": "test"})

    def test_cdn_only(self):
        for url in [
            "http://cdn.discordapp.com/x",
            "https://cdn.discordapp.com@localhost/a",
            "https://cdn.discordapp.com.localhost/x",
            "https://127.0.0.1/a",
            "file:///a",
        ]:
            with self.assertRaises(ValueError):
                check_url(url)
        check_url("https://cdn.discordapp.com/attachments/test")
        with self.assertRaises(ValueError):
            image_data(b"<html>error</html>")

    def test_qq_friend_and_echo(self):
        event = {
            "post_type": "message",
            "message_type": "private",
            "user_id": 1,
            "self_id": 2,
            "sub_type": "friend",
            "message": [{"type": "text", "data": {"text": "hello"}}],
        }
        self.assertEqual(parse_event(event), Message("qq", "1", None, "hello"))
        for changes in [
            {"user_id": 2},
            {"message": "hello"},
            {"sub_type": "group"},
            {"post_type": "message_sent"},
        ]:
            self.assertIsNone(parse_event({**event, **changes}))

    def test_qq_output_is_literal(self):
        payloads = list(actions(Message("qq", "1", "9", "hi"), Reply("[CQ:at,qq=all]", b"mp3")))
        self.assertEqual(payloads[0]["params"]["message"][0]["type"], "text")
        self.assertEqual(payloads[1]["params"]["message"][0]["data"]["file"], "base64://bXAz")


class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_discord_event_to_send(self):
        api = AsyncMock()
        api.ask.return_value = Reply("reply", b"mp3")
        mem = Memory()
        self.addCleanup(mem.close)
        engine = Sakura(Settings(discord_users={"1"}, channels={"8"}, images=True), mem, api)
        bot = DiscordBot(engine)
        channel = SimpleNamespace(id=8, send=AsyncMock())
        event = SimpleNamespace(
            author=SimpleNamespace(id=1, bot=False),
            webhook_id=None,
            guild=object(),
            channel=channel,
            content="!s hello",
            attachments=[
                SimpleNamespace(content_type="image/png", url="https://cdn.discordapp.com/test")
            ],
        )
        await bot.on_message(event)
        api.ask.assert_awaited_with("hello", [], [], "https://cdn.discordapp.com/test", False)
        self.assertEqual(channel.send.await_count, 2)
        event.author.bot = True
        self.assertIsNone(parse_message(event))
        await bot.close()

    async def test_local_onebot_websocket_roundtrip(self):
        async def handler(request):
            ws = web.WebSocketResponse()
            await ws.prepare(request)
            await ws.send_json(
                {
                    "post_type": "message",
                    "message_type": "group",
                    "group_id": 7,
                    "user_id": 1,
                    "self_id": 2,
                    "message": [{"type": "text", "data": {"text": "!s hello"}}],
                }
            )
            received.set_result(await ws.receive_json())
            await ws.close()
            return ws

        received = asyncio.get_running_loop().create_future()
        app = web.Application()
        app.router.add_get("/", handler)
        db = Memory()
        self.addCleanup(db.close)
        api = AsyncMock()
        api.ask.return_value = Reply("ok")
        engine = Sakura(Settings(qq_users={"1"}, groups={"7"}), db, api)
        async with (
            TestServer(app) as server,
            aiohttp.ClientSession() as client,
            client.ws_connect(server.make_url("/")) as ws,
        ):
            await asyncio.wait_for(listen(engine, ws), 4)
        action = received.result()
        self.assertEqual(action["action"], "send_group_msg")
        self.assertEqual(
            action["params"],
            {"group_id": 7, "message": [{"type": "text", "data": {"text": "ok"}}]},
        )

    async def test_local_openai_http_contract(self):
        requests = []

        async def handler(request):
            body = await request.json()
            requests.append((request.headers.get("Authorization"), body))
            if request.path == "/responses":
                return web.json_response(
                    {
                        "output": [
                            {
                                "type": "message",
                                "content": [{"type": "output_text", "text": "hello"}],
                            }
                        ]
                    }
                )
            return web.json_response(
                {"choices": [{"message": {"audio": {"data": "bXAz", "transcript": "hi"}}}]}
            )

        app = web.Application()
        app.router.add_post("/responses", handler)
        app.router.add_post("/chat/completions", handler)
        async with TestServer(app) as server, aiohttp.ClientSession() as client:
            ai = OpenAI(Settings(key="fixture"), client)
            with patch("sakura.provider.API", str(server.make_url("/")).rstrip("/")):
                ai.image = AsyncMock(return_value=image_data(b"\xff\xd8\xffabc"))
                self.assertEqual(
                    await ai.ask("hi", [], ["test"], "photo", False), Reply("hello")
                )
                self.assertEqual(await ai.ask("hi", [], [], None, True), Reply("hi", b"mp3"))
        self.assertEqual(requests[0][0], "Bearer fixture")
        self.assertFalse(requests[0][1]["store"])
        self.assertEqual(requests[0][1]["input"][-1]["content"][1]["type"], "input_image")
        self.assertEqual(requests[1][1]["modalities"], ["text", "audio"])
