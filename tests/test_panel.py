"""Control panel integration tests. No external connections or real credentials."""

import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import TestClient, TestServer
from dotenv import dotenv_values

from sakura import panel

CONFIG = {
    "OPENAI_API_KEY": "fake-api-secret",
    "DISCORD_TOKEN": "fake-discord-secret",
    "DISCORD_USER_IDS": "1,2",
    "ONEBOT_TOKEN": "fake-qq-secret",
    "ONEBOT_URL": "ws://127.0.0.1:3001/",
    "QQ_USER_IDS": "3",
}
HOST = "127.0.0.1:45678"
TOKEN = "fake-panel-secret"
HEADERS = {"Host": HOST, "Origin": "http://" + HOST, "Authorization": "Bearer " + TOKEN}


class PanelTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Keep unrelated OS variables (e.g. SystemRoot on Windows).
        self.enterContext(patch.dict(os.environ))
        for key in panel.KEYS:
            os.environ.pop(key, None)
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / ".env"
        self.ready = asyncio.Event()
        self.stopped = asyncio.Event()
        self.service = panel.Panel(self.path, self.simulate)
        self.addAsyncCleanup(self.service.stop)
        app = panel.application(self.service, TOKEN, HOST)
        self.client = await self.enterAsyncContext(TestClient(TestServer(app)))

    async def simulate(self, cfg, status, count):
        status("discord", "online")
        count("discord")
        self.ready.set()
        try:
            await asyncio.Event().wait()
        finally:
            self.stopped.set()

    async def api(self, action, data=None, *, expected=200):
        if action == "state":
            response = await self.client.get("/api/state", headers=HEADERS)
        else:
            response = await self.client.post(
                "/api/" + action, json=data or {}, headers=HEADERS
            )
        self.assertEqual(response.status, expected)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        body = await response.text()
        for secret in (TOKEN, *(CONFIG[key] for key in panel.SECRETS)):
            self.assertNotIn(secret, body)
        return await response.json()

    async def test_preserves_unmanaged_settings_and_credentials(self):
        self.path.write_text(
            "# retained\nSAKURA_DB=notes.db\nOTHER=existing\n", encoding="utf-8"
        )
        self.assertFalse((await self.api("state"))["configured"])
        saved = await self.api("save", CONFIG)
        self.assertTrue(saved["configured"])
        self.assertEqual(saved["saved"], dict.fromkeys(panel.SECRETS, True))
        persona = "Sakura's 茶室 ${LITERAL}"
        updated = await self.api("save", {"SAKURA_PERSONA": persona, "ENABLE_IMAGES": "1"})
        self.assertEqual(updated["values"]["SAKURA_PERSONA"], persona)
        self.assertEqual(updated["values"]["ENABLE_IMAGES"], "1")
        self.assertEqual(updated, await self.api("state"))
        disk = dotenv_values(self.path, interpolate=False)
        self.assertIn("# retained", self.path.read_text(encoding="utf-8"))
        self.assertEqual(disk["OTHER"], "existing")
        self.assertEqual(disk["SAKURA_DB"], "notes.db")
        for key, value in CONFIG.items():
            self.assertEqual(disk[key], value)
        if os.name == "posix":
            self.assertEqual(self.path.stat().st_mode & 0o077, 0)

    async def test_malformed_onebot_url_not_echoed(self):
        self.path.write_text("ONEBOT_URL=ws://127.0.0.1:3001/?token=fake-qq-secret")
        self.assertEqual((await self.api("state"))["values"]["ONEBOT_URL"], "")

    async def test_invalid_edits_are_atomic(self):
        await self.api("save", CONFIG)
        original = self.path.read_bytes()
        for change in [
            {"SAKURA_DB": "other.db"},
            {"OPENAI_API_KEY": "do not return this value"},
            {"SAKURA_PERSONA": "hello\nDISCORD_TOKEN=replaced"},
            {"SAKURA_PERSONA": "x" * 2049},
            {"ENABLE_IMAGES": True},
            {"DISCORD_USER_IDS": ""},
            {"ONEBOT_URL": "ws://example.invalid:3000"},
        ]:
            with self.subTest(keys=list(change)):
                error = await self.api("save", change, expected=400)
                self.assertNotIn("do not return", str(error))
                self.assertEqual(self.path.read_bytes(), original)
                self.assertEqual(list(self.path.parent.iterdir()), [self.path])
        with patch.object(panel.os, "replace", side_effect=OSError("disk full")):
            error = await self.api("save", {"ENABLE_IMAGES": "1"}, expected=500)
        self.assertEqual(error, {"error": "storage"})
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    async def test_environment_settings_are_locked(self):
        os.environ["OPENAI_API_KEY"] = CONFIG["OPENAI_API_KEY"]
        state = await self.api("state")
        self.assertEqual(state["locked"], ["OPENAI_API_KEY"])
        self.assertTrue(state["saved"]["OPENAI_API_KEY"])
        self.assertEqual(await self.api("save", CONFIG, expected=400), {"error": "locked"})
        self.assertFalse(self.path.exists())

    @unittest.skipUnless(os.name == "posix", "Symbolic links may require privileges on Windows")
    async def test_symlink_writes_are_blocked(self):
        original = self.path.parent / "original"
        original.write_text("OTHER=existing")
        self.path.symlink_to(original)
        self.assertEqual(await self.api("save", CONFIG, expected=400), {"error": "symlink"})
        self.assertTrue(self.path.is_symlink())
        self.assertEqual(original.read_text(), "OTHER=existing")

    async def test_guard_rejects_other_hosts_origins_and_bad_tokens(self):
        for change in [
            {"Host": "other.example"},
            {"Origin": "null"},
            {"Origin": "http://other.example"},
            {"Authorization": "Bearer different"},
            {"Authorization": ""},
        ]:
            headers = {**HEADERS, **change}
            response = await self.client.get("/api/state", headers=headers)
            self.assertEqual(response.status, 403)
            response = await self.client.post("/api/quit", json={}, headers=headers)
            self.assertEqual(response.status, 403)
        no_origin = {k: v for k, v in HEADERS.items() if k != "Origin"}
        self.assertEqual((await self.client.get("/api/state", headers=no_origin)).status, 200)
        response = await self.client.post("/api/quit", json={}, headers=no_origin)
        self.assertEqual(response.status, 403)
        response = await self.client.post("/api/quit", data="{}", headers=HEADERS)
        self.assertEqual(response.status, 415)
        response = await self.client.post("/api/quit", json=["array"], headers=HEADERS)
        self.assertEqual(response.status, 400)
        self.assertFalse(self.service.done.is_set())
        self.assertEqual((await self.client.get("/.env", headers=HEADERS)).status, 404)

    async def test_start_stop_restart_and_quit(self):
        await self.api("start", expected=400)
        await self.api("save", CONFIG)
        self.assertTrue((await self.api("start"))["running"])
        await asyncio.wait_for(self.ready.wait(), 2)
        state = await self.api("state")
        self.assertEqual(state["platforms"]["discord"], "online")
        self.assertEqual(state["counts"], {"discord": 1, "qq": 0})
        for action in ("start", "save", "verify"):
            self.assertEqual(await self.api(action, expected=400), {"error": "running"})
        stopped = await self.api("stop")
        self.assertTrue(self.stopped.is_set())
        self.assertFalse(stopped["running"])
        self.assertEqual(stopped["uptime"], 0)
        self.assertEqual(stopped["platforms"]["discord"], "offline")
        self.ready.clear()
        await self.api("start")
        await asyncio.wait_for(self.ready.wait(), 2)
        self.assertEqual((await self.api("state"))["counts"]["discord"], 1)
        self.assertEqual(await self.api("quit"), {"ok": True})
        self.assertTrue(self.service.done.is_set())

    async def test_worker_failure_hides_transport_details(self):
        self.service.serve = AsyncMock(side_effect=RuntimeError(CONFIG["DISCORD_TOKEN"]))
        await self.api("save", CONFIG)
        await self.api("start")
        await asyncio.wait_for(self.service.task, 2)
        state = await self.api("state")
        self.assertFalse(state["running"])
        self.assertTrue(state["error"])
        self.assertFalse((await self.api("save", {"ENABLE_IMAGES": "1"}))["error"])

    async def test_rehearsal_is_isolated_and_checks_use_saved_settings(self):
        demo = await self.api("demo")
        self.assertEqual(
            demo, {"before": False, "paired": True, "group": False, "after": False}
        )
        self.assertFalse(self.path.exists())
        await self.api("save", CONFIG)
        checks = {"openai": "model", "discord": "auth", "qq": "timeout"}
        with patch("sakura.checks.verify", new=AsyncMock(return_value=checks)) as verify:
            self.assertEqual(await self.api("verify"), checks)
        verify.assert_awaited_once()
        self.assertEqual(verify.await_args.args[0].discord_users, {"1", "2"})
        self.assertFalse(self.service.running)
