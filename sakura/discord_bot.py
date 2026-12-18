"""Discord bot account only. Suppress mentions and link previews in replies."""

import asyncio
import io
import logging

import discord

from .core import Message

logger = logging.getLogger(__name__)


def parse_message(event):
    if event.author.bot or event.webhook_id:
        return None
    if event.guild is None and event.channel.type != discord.ChannelType.private:
        return None
    room = None if event.guild is None else str(event.channel.id)
    image = next(
        (a.url for a in event.attachments if (a.content_type or "").startswith("image/")), None
    )
    return Message("discord", str(event.author.id), room, event.content, image)


class DiscordBot(discord.Client):
    def __init__(self, engine, status=None):
        intents = discord.Intents.none()
        intents.guilds = True
        intents.messages = True
        intents.message_content = True
        super().__init__(intents=intents, allowed_mentions=discord.AllowedMentions.none())
        self.engine = engine
        self.report = status
        self._replies = set()
        self._stopping = False

    def report_state(self, state):
        if self.report:
            self.report("discord", state)

    async def on_ready(self):
        self.report_state("online")
        logger.info("Discord ready")

    async def on_resumed(self):
        self.report_state("online")

    async def on_disconnect(self):
        self.report_state("offline")

    async def on_message(self, event):
        message = parse_message(event)
        if message is None or self._stopping or self.is_closed():
            return
        task = asyncio.current_task()
        self._replies.add(task)
        try:
            result = await self.engine.handle(message)
            if not result:
                return
            await event.channel.send(result.text, suppress_embeds=True)
            if result.audio:
                await event.channel.send(
                    file=discord.File(io.BytesIO(result.audio), filename="sakura.mp3")
                )
        finally:
            self._replies.discard(task)

    async def close(self):
        # The dashboard may stop the service without stopping the event loop.
        # Drain pending handlers before their SQLite and HTTP clients go away.
        self._stopping = True
        replies = list(self._replies)
        for task in replies:
            task.cancel()
        await asyncio.gather(*replies, return_exceptions=True)
        await super().close()

    async def on_error(self, event_method, *args, **kwargs):
        logger.error("Discord event failed (%s)", event_method)


async def run(engine, status=None):
    bot = DiscordBot(engine, status)
    bot.report_state("connecting")
    final = "offline"
    try:
        async with bot:
            await bot.start(engine.cfg.discord_token)
    except Exception:
        final = "error"
        raise
    finally:
        bot.report_state(final)
        bot.report = None
