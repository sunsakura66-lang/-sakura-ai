"""Read-only connectivity checks. Return only bounded status labels to the panel."""

import asyncio
import re
import secrets

import aiohttp

from .config import Settings, validate_onebot_url

_MODELS = "https://api.openai.com/v1/models/"
_DISCORD = "https://discord.com/api/v10/users/@me"
_DEADLINE = 7.5  # Leave room for WebSocket shutdown inside the eight-second budget.


def block_redirects() -> aiohttp.TraceConfig:
    """Stop redirected upgrades before aiohttp can issue a second request."""
    trace = aiohttp.TraceConfig()

    async def reject(session, context, params):
        raise aiohttp.ClientError("Unexpected redirect")

    trace.on_request_redirect.append(reject)
    return trace


async def _identity(session, url, authorization, model=None):
    async with session.get(
        url, headers={"Authorization": authorization}, allow_redirects=False
    ) as response:
        if response.status in (401, 403):
            return "auth"
        if model and response.status == 404:
            return "model"
        if response.status != 200:
            return "unavailable"
        data = await response.json()
        if not isinstance(data, dict):
            return "unavailable"
        if model:
            return "ok" if data.get("id") == model else "model"
        return "ok" if data.get("id") and data.get("bot") is True else "unavailable"


async def _onebot(session, cfg):
    validate_onebot_url(cfg.onebot_url)
    if not cfg.onebot_token:
        return "auth"
    echo = secrets.token_hex(16)
    async with session.ws_connect(
        cfg.onebot_url,
        headers={"Authorization": "Bearer " + cfg.onebot_token},
        timeout=aiohttp.ClientWSTimeout(ws_close=0.2),
        max_msg_size=1024 * 1024,
    ) as ws:
        await ws.send_json({"action": "get_login_info", "params": {}, "echo": echo})
        async for frame in ws:
            if frame.type != aiohttp.WSMsgType.TEXT:
                continue
            try:
                msg = frame.json()
            except ValueError:
                continue
            if not isinstance(msg, dict) or msg.get("echo") != echo or "post_type" in msg:
                continue
            data = msg.get("data")
            if (
                msg.get("status") == "ok"
                and msg.get("retcode") == 0
                and isinstance(data, dict)
                and data.get("user_id")
            ):
                return "ok"
            return "unavailable"
    return "unavailable"


async def _probe(session, cfg, service, deadline):
    try:
        async with asyncio.timeout_at(deadline):
            if service == "openai" and cfg.key:
                if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.:_-]{0,199}", cfg.model):
                    return "model"
                return await _identity(
                    session, _MODELS + cfg.model, "Bearer " + cfg.key, cfg.model
                )
            if service == "discord" and cfg.discord_token:
                return await _identity(session, _DISCORD, "Bot " + cfg.discord_token)
            if service == "qq" and cfg.onebot_url:
                return await _onebot(session, cfg)
            return "skipped"
    except TimeoutError:
        return "timeout"
    except aiohttp.WSServerHandshakeError as error:
        return "auth" if error.status in (401, 403) else "unavailable"
    except (aiohttp.ClientError, OSError, ValueError, RecursionError):
        return "unavailable"


async def verify(cfg: Settings) -> dict[str, str]:
    """Check configured services concurrently. No inference, account writes or bot messages."""
    deadline = asyncio.get_running_loop().time() + _DEADLINE
    async with aiohttp.ClientSession(
        cookie_jar=aiohttp.DummyCookieJar(), trace_configs=[block_redirects()]
    ) as session:
        services = ("openai", "discord", "qq")
        results = await asyncio.gather(*(_probe(session, cfg, s, deadline) for s in services))
        return dict(zip(services, results, strict=True))
