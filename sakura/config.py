"""Read an explicit working-directory .env without exposing secrets in repr."""

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_PERSONA = (
    "You are Sakura, a warm and curious AI companion. Match the user's language, "
    "prefer Traditional Chinese when unsure, and keep replies concise. "
    "Use playful expressions such as 喵 sparingly. Admit uncertainty."
)


def validate_onebot_url(url: str) -> None:
    # Accept a single canonical loopback destination parser across all clients.
    match = re.fullmatch(r"ws://(?:127\.0\.0\.1|\[::1\]):([0-9]{1,5})/?", url)
    if not match or not 1 <= int(match.group(1)) <= 65535:
        raise ValueError("Use a local OneBot URL such as ws://127.0.0.1:3001/")


@dataclass(frozen=True)
class Settings:
    key: str = field(default="", repr=False)
    model: str = "gpt-5.4-mini"
    audio_model: str = "gpt-audio-1.5"
    voice: str = "alloy"
    persona: str = DEFAULT_PERSONA
    db: str = "data/sakura.sqlite3"
    images: bool = False
    speech: bool = False
    discord_token: str = field(default="", repr=False)
    discord_users: frozenset[str] = frozenset()
    channels: frozenset[str] = frozenset()
    onebot_url: str = ""
    onebot_token: str = field(default="", repr=False)
    qq_users: frozenset[str] = frozenset()
    groups: frozenset[str] = frozenset()

    @classmethod
    def load(cls, env=None):
        if env is None:
            from dotenv import dotenv_values

            env = {**dotenv_values(Path.cwd() / ".env", interpolate=False), **os.environ}

        def get(name, default=""):
            return (env.get(name) or "").strip() or default

        def ids(name):
            values = frozenset(v.strip() for v in get(name).split(",") if v.strip())
            if any(
                not v.isascii() or not v.isdecimal() or len(v) > 20 or v.startswith("0")
                for v in values
            ):
                raise ValueError(f"Invalid IDs in {name}")
            return values

        def flag(name):
            if get(name, "0") not in {"0", "1"}:
                raise ValueError(f"Use 0 or 1 for {name}")
            return get(name) == "1"

        cfg = cls(
            key=get("OPENAI_API_KEY"),
            model=get("SAKURA_MODEL", cls.model),
            audio_model=get("SAKURA_AUDIO_MODEL", cls.audio_model),
            voice=get("SAKURA_VOICE", cls.voice),
            persona=get("SAKURA_PERSONA", cls.persona),
            db=get("SAKURA_DB", cls.db),
            images=flag("ENABLE_IMAGES"),
            speech=flag("ENABLE_VOICE"),
            discord_token=get("DISCORD_TOKEN"),
            discord_users=ids("DISCORD_USER_IDS"),
            channels=ids("DISCORD_CHANNEL_IDS"),
            onebot_url=get("ONEBOT_URL"),
            onebot_token=get("ONEBOT_TOKEN"),
            qq_users=ids("QQ_USER_IDS"),
            groups=ids("QQ_GROUP_IDS"),
        )
        if not cfg.key:
            raise ValueError("Missing OPENAI_API_KEY")
        for token in (cfg.key, cfg.discord_token, cfg.onebot_token):
            if token and (not token.isascii() or not token.isprintable() or " " in token):
                raise ValueError("Keys and tokens must use visible ASCII without spaces")
        if not (cfg.discord_token or cfg.onebot_url):
            raise ValueError("Configure DISCORD_TOKEN or ONEBOT_URL")
        if cfg.discord_token and not cfg.discord_users:
            raise ValueError("Set DISCORD_USER_IDS to restrict access")
        if cfg.onebot_url or cfg.onebot_token:
            validate_onebot_url(cfg.onebot_url)
            if not cfg.onebot_token or not cfg.qq_users:
                raise ValueError("Set ONEBOT_TOKEN and QQ_USER_IDS")
        return cfg
