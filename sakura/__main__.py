"""Run with python -m sakura --demo or python -m sakura."""

import argparse
import asyncio
import contextlib
import logging
import os

from .config import Settings
from .core import Message, Reply, Sakura
from .memory import Memory


async def demo():
    class Echo:
        async def ask(self, prompt, history, notes, image_url, voice):
            return Reply("離線示範 · 這次模型可讀的筆記：" + (" / ".join(notes) or "無"))

    cfg = Settings(discord_users={"1"}, qq_users={"2"}, groups={"3"})
    db = Memory()
    engine = Sakura(cfg, db, Echo())

    async def say(platform, user, text, room=None):
        reply = await engine.handle(Message(platform, user, room, text))
        label = "Discord" if platform == "discord" else "QQ"
        print(f"{label} {'群組' if room else '私訊'} › {text}")
        print(f"  Sakura › {reply.text}")
        return reply.text

    try:
        print("🌸 Sakura | 本機示範，不連網、不寫入資料庫檔案")
        await say("discord", "1", "!remember 我喜歡抹茶")
        await say("qq", "2", "!memory")
        issued = await say("discord", "1", "!link")
        token = issued.split("!link ")[1].split()[0]
        await say("qq", "2", "!link " + token)
        await say("qq", "2", "!memory")
        await say("qq", "2", "!s 我喜歡什麼？", "3")
        await say("discord", "1", "!unlink")
        await say("qq", "2", "!memory")
    finally:
        db.close()


async def serve(cfg, status=None, on_request=None):
    import aiohttp

    from . import discord_bot, onebot
    from .provider import OpenAI

    db = Memory(cfg.db)
    try:
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=60), cookie_jar=aiohttp.DummyCookieJar()
        ) as session:
            engine = Sakura(cfg, db, OpenAI(cfg, session), on_request=on_request)
            async with asyncio.TaskGroup() as group:
                if cfg.discord_token:
                    group.create_task(discord_bot.run(engine, status=status))
                if cfg.onebot_url:
                    group.create_task(onebot.run(engine, status=status))
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="Sakura AI 🌸")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--demo", action="store_true", help="offline memory demo")
    group.add_argument("--check", action="store_true", help="validate local configuration only")
    group.add_argument("--panel", action="store_true", help="open the local control panel")
    parser.add_argument("--no-browser", action="store_true", help="print the private panel URL")
    args = parser.parse_args()
    if args.no_browser and not args.panel:
        parser.error("--no-browser requires --panel")
    if args.panel:
        from .panel import launch

        if os.name == "posix":
            os.umask(0o077)
        logging.getLogger("discord").setLevel(logging.CRITICAL)
        with contextlib.suppress(KeyboardInterrupt):
            asyncio.run(launch(args.no_browser))
        return
    if args.demo:
        asyncio.run(demo())
        return
    try:
        cfg = Settings.load()
    except ValueError as exc:
        parser.error(str(exc))
    if args.check:
        print(
            f"Local config OK | Discord={bool(cfg.discord_token)} QQ={bool(cfg.onebot_url)} "
            f"images={cfg.images} voice={cfg.speech} | credentials unverified"
        )
        return
    if os.name == "posix":
        os.umask(0o077)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("discord").setLevel(logging.CRITICAL)
    try:
        asyncio.run(serve(cfg))
    except KeyboardInterrupt:
        pass
    except Exception as exc:  # noqa: BLE001 - sanitize transport errors at the boundary
        errors = getattr(exc, "exceptions", [exc])
        parser.exit(1, "Startup failed: " + ", ".join(type(e).__name__ for e in errors) + "\n")


if __name__ == "__main__":
    main()
