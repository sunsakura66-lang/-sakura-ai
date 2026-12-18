import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from sakura.config import Settings
from sakura.core import Message, Reply, Sakura
from sakura.memory import Memory


class EngineTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.time = 1000
        self.db = Memory(clock=lambda: self.time)
        self.addCleanup(self.db.close)
        self.cfg = Settings(
            discord_users={"1", "2"}, qq_users={"1", "2"}, groups={"7"}, channels={"8"}
        )
        self.api = AsyncMock()
        self.api.ask.return_value = Reply("ok")
        self.bot = Sakura(self.cfg, self.db, self.api, lambda: self.time)

    async def say(self, text, platform="discord", user="1", room=None):
        return await self.bot.handle(Message(platform, user, room, text))

    async def code(self):
        return (await self.say("!link")).text.split("!link ")[1].split()[0]

    async def pair(self):
        code = await self.code()
        result = await self.say("!link " + code, "qq")
        self.assertIn("成功", result.text)
        return code

    async def test_allowlists_and_group_trigger(self):
        self.assertIsNone(await self.say("hello", user="3"))
        self.assertIsNone(await self.say("!s hello", room="9"))
        self.assertIsNone(await self.say("hello", room="8"))
        self.assertIsNone(await self.say("!s hello", "unknown"))
        self.api.ask.assert_not_awaited()
        self.assertEqual(await self.say("!s hello", room="8"), Reply("ok"))

    async def test_pair_scope_and_unlink(self):
        await self.say("!remember apple")
        self.assertNotIn("apple", (await self.say("!memory", "qq")).text)
        code = await self.pair()
        self.assertIn("apple", (await self.say("!memory", "qq")).text)
        self.assertNotIn("apple", (await self.say("!memory", "qq", "2")).text)
        await self.say("!remember pear", "qq")
        await self.say("hi", "qq")
        self.assertEqual(self.api.ask.await_args.args[2], ["apple", "pear"])
        await self.say("!unlink")
        self.assertNotIn(("qq:1", None), self.bot.history)
        self.assertNotIn("apple", (await self.say("!memory", "qq")).text)
        self.assertIn("pear", (await self.say("!memory", "qq")).text)
        self.assertIn("無效", (await self.say("!link " + code, "qq", "2")).text)

    async def test_expiry_and_rotation(self):
        old = await self.code()
        code = await self.code()
        self.assertIn("無效", (await self.say("!link " + old, "qq")).text)
        self.assertIn("無效", (await self.say("!link " + code, user="2")).text)
        self.time += 300
        self.assertIn("無效", (await self.say("!link " + code, "qq")).text)

    async def test_group_cannot_read_private_notes_or_history(self):
        await self.say("!remember apple")
        await self.say("private question")
        self.time += 4
        for cmd in ["!link", "!memory", "!forget", "!remember orange", "!unlink"]:
            self.assertIn("私訊", (await self.say(cmd, room="8")).text)
        await self.say("!s hello", room="8")
        self.api.ask.assert_awaited_with("hello", [], [], None, False)
        self.assertEqual(self.db.notes("discord:1"), [("discord:1", "apple")])

    async def test_forget_preserves_peers_own_notes(self):
        await self.pair()
        await self.say("!remember mine")
        await self.say("!remember yours", "qq")
        await self.say("!forget")
        self.assertEqual(self.db.notes("discord:1"), [("qq:1", "yours")])

    async def test_numbered_forget_never_indexes_shared_notes(self):
        await self.pair()
        await self.say("!remember shared", "qq")
        await self.say("!remember first")
        await self.say("!remember second")
        await self.say("!remember other", "qq")
        self.assertEqual(
            (await self.say("!memory")).text,
            "我 1 · first\n我 2 · second\n配對 · shared\n配對 · other",
        )
        for arg in ("0", "-1", "3", "1 extra", "x", "9" * 5000):
            await self.say("!forget " + arg)
        self.assertEqual(len(self.db.notes("discord:1")), 4)
        await self.say("!forget 1", room="8")
        self.assertEqual(len(self.db.notes("discord:1")), 4)
        await self.say("hello")
        await self.say("hello", "qq")
        await self.say("!forget 1")
        self.assertFalse(self.bot.history)
        self.assertEqual(
            (await self.say("!memory")).text, "我 1 · second\n配對 · shared\n配對 · other"
        )

    async def test_status_does_not_share_note_contents_or_call_model(self):
        await self.say("!remember my private note")
        self.assertIn("未配對", (await self.say("!status")).text)
        await self.pair()
        status = (await self.say("!status")).text
        self.assertIn("已配對", status)
        self.assertIn("1/5", status)
        self.assertNotIn("my private note", status)
        self.assertNotIn("qq:1", status)
        self.assertNotIn("1/5", (await self.say("!status", room="8")).text)
        self.api.ask.assert_not_awaited()

    async def test_code_exposed_in_group_or_chat_is_never_shared_with_model(self):
        for room in ("8", None):
            code = await self.code()
            reply = await self.say("!s " + code, room=room)
            self.assertNotIn(code, reply.text)
            self.assertIn("作廢", reply.text)
            self.assertIn("無效", (await self.say("!link " + code, "qq")).text)
        self.api.ask.assert_not_awaited()

    async def test_request_callback_counts_attempts_once(self):
        requests = []
        self.bot = Sakura(
            self.cfg, self.db, self.api, clock=lambda: self.time, on_request=requests.append
        )
        await self.say("!status")
        await self.say("!voice disabled")
        await self.say("!s hello", room="8")
        await self.say("too soon")
        await self.say("hi", "qq")
        self.assertEqual(requests, ["discord", "qq"])
        self.assertEqual(self.api.ask.await_count, len(requests))

    async def test_removed_account_notes_not_shared_after_allowlist_change(self):
        await self.pair()
        await self.say("!remember secret", "qq")
        self.bot = Sakura(Settings(discord_users={"1"}, qq_users={"2"}), self.db, self.api)
        self.assertNotIn("secret", (await self.say("!memory")).text)
        await self.say("hello")
        self.api.ask.assert_awaited_with("hello", [], [], None, False)

    async def test_private_request_revoked_in_flight(self):
        await self.pair()
        started = asyncio.Event()
        release = asyncio.Event()

        async def answer(*args):
            started.set()
            await release.wait()
            return Reply("private")

        self.api.ask.side_effect = answer
        task = asyncio.create_task(self.say("hello"))
        await asyncio.wait_for(started.wait(), 1)
        await self.say("!unlink", "qq")
        release.set()
        self.assertIsNone(await task)
        self.assertFalse(self.bot.history)

    async def test_rate_limits_context_and_clear(self):
        await self.say("one")
        await self.say("two")
        self.api.ask.assert_awaited_once()
        self.time += 4
        await self.say("three")
        self.assertEqual(self.api.ask.await_args.args[1], [("one", "ok")])
        self.time += 1801
        await self.say("four")
        self.assertEqual(self.api.ask.await_args.args[1], [])
        await self.say("!clear")
        self.assertFalse(self.bot.history)

    async def test_cost_controls(self):
        await self.say("!voice hi")
        await self.bot.handle(Message("qq", "1", None, "", "https://example.org/"))
        await self.say("x" * 2001)
        self.api.ask.assert_not_awaited()

    async def test_errors_do_not_leak_or_lock(self):
        self.api.ask.side_effect = RuntimeError("private message")
        with self.assertLogs(level="WARNING") as logs:
            reply = await self.say("private message")
        self.assertNotIn("private message", reply.text + str(logs.output))
        self.assertFalse(self.bot.busy)

    def test_persistence_after_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "nested" / "db.sqlite3"
            mem = Memory(db)
            mem.remember("qq:1", "apple")
            mem.link("qq:1", "")
            mem.close()
            mem = Memory(db)
            try:
                self.assertFalse(mem.pending)
                self.assertEqual(mem.notes("qq:1"), [("qq:1", "apple")])
            finally:
                mem.close()
