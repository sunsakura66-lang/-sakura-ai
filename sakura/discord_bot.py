"""Discord bot account only. Suppress mentions and link previews in replies."""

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
    def __init__(self, engine):
        intents = discord.Intents.none()
        intents.guilds = True
        intents.messages = True
        intents.message_content = True
        super().__init__(intents=intents, allowed_mentions=discord.AllowedMentions.none())
        self.engine = engine

    async def on_ready(self):
        logger.info("Discord ready")

    async def on_message(self, event):
        message = parse_message(event)
        if message is None:
            return
        result = await self.engine.handle(message)
        if not result:
            return
        await event.channel.send(result.text, suppress_embeds=True)
        if result.audio:
            await event.channel.send(
                file=discord.File(io.BytesIO(result.audio), filename="sakura.mp3")
            )

    async def on_error(self, event_method, *args, **kwargs):
        logger.error("Discord event failed (%s)", event_method)


async def run(engine):
    async with DiscordBot(engine) as bot:
        await bot.start(engine.cfg.discord_token)
