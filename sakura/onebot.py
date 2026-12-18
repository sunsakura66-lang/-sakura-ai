"""OneBot 11 forward WebSocket, array messages only."""

import asyncio
import base64
import logging
import secrets

import aiohttp

from .checks import block_redirects
from .config import validate_onebot_url
from .core import Message

logger = logging.getLogger(__name__)


def parse_event(event):
    if not isinstance(event, dict) or event.get("post_type") != "message":
        return None
    kind = event.get("message_type")
    if kind not in ("private", "group"):
        return None
    if kind == "private" and event.get("sub_type") != "friend":
        return None
    user = str(event.get("user_id"))
    if not user.isascii() or not user.isdecimal() or user == str(event.get("self_id")):
        return None
    parts = event.get("message")
    if not isinstance(parts, list):
        return None
    room = str(event.get("group_id")) if kind == "group" else None
    if room is not None and (not room.isascii() or not room.isdecimal()):
        return None
    texts = []
    image = None
    for part in parts:
        if not isinstance(part, dict) or not isinstance(part.get("data"), dict):
            return None
        data = part["data"]
        if part.get("type") == "text":
            texts.append(str(data.get("text", "")))
        if part.get("type") == "image" and not image:
            image = data.get("url")
            if not isinstance(image, str) or not image:
                return None
    return Message("qq", user, room, "".join(texts), image)


def actions(message, result):
    if message.room is None:
        action, target = "send_private_msg", {"user_id": int(message.user)}
    else:
        action, target = "send_group_msg", {"group_id": int(message.room)}
    segments = [{"type": "text", "data": {"text": result.text}}]
    if result.audio:
        encoded = base64.b64encode(result.audio).decode("ascii")
        segments.append({"type": "record", "data": {"file": "base64://" + encoded}})
    for segment in segments:
        yield {
            "action": action,
            "params": {**target, "message": [segment]},
            "echo": secrets.token_hex(8),
        }


async def respond(engine, ws, message):
    try:
        result = await engine.handle(message)
        if result:
            for action in actions(message, result):
                await ws.send_json(action)
    except Exception as exc:  # noqa: BLE001 - sanitize transport errors at the boundary
        logger.warning("OneBot reply failed (%s)", type(exc).__name__)


async def listen(engine, ws):
    tasks = set()
    try:
        async for frame in ws:
            if frame.type != aiohttp.WSMsgType.TEXT:
                continue
            try:
                event = frame.json()
            except (ValueError, RecursionError):
                continue
            if isinstance(event, dict) and event.get("status") == "failed":
                logger.warning("OneBot action rejected")
            message = parse_event(event)
            if message and engine.allowed(message) and len(tasks) < 16:
                task = asyncio.create_task(respond(engine, ws, message))
                tasks.add(task)
                task.add_done_callback(tasks.discard)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def run(engine, status=None):
    cfg = engine.cfg
    delay = 1

    def report(state):
        if status:
            status("qq", state)

    final = "offline"
    try:
        validate_onebot_url(cfg.onebot_url)
        async with aiohttp.ClientSession(
            cookie_jar=aiohttp.DummyCookieJar(),
            timeout=aiohttp.ClientTimeout(total=15),
            trace_configs=[block_redirects()],
        ) as session:
            while True:
                report("connecting")
                try:
                    async with session.ws_connect(
                        cfg.onebot_url,
                        heartbeat=25,
                        timeout=aiohttp.ClientWSTimeout(ws_close=1),
                        headers={"Authorization": "Bearer " + cfg.onebot_token},
                    ) as ws:
                        logger.info("OneBot connected")
                        report("online")
                        delay = 1
                        await listen(engine, ws)
                    report("offline")
                except (aiohttp.ClientError, OSError, TimeoutError) as exc:
                    report("error")
                    logger.warning("OneBot unavailable (%s)", type(exc).__name__)
                await asyncio.sleep(delay)
                delay = min(delay * 2, 60)
    except Exception:
        final = "error"
        raise
    finally:
        report(final)
