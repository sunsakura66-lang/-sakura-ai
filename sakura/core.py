"""Transport-neutral message handling. Only direct messages may access notes."""

import asyncio
import logging
import time
from dataclasses import dataclass

from .config import Settings
from .memory import Memory

logger = logging.getLogger(__name__)

HELP = """🌸 Sakura
私訊直接聊天，群組請用 !s 內容
!voice 內容 · AI 語音回覆
!clear · 清除此處的短期對話
以下限私訊：
!remember 內容 · 存一筆私人筆記
!status · 查看配對狀態、筆記數量及功能
!memory · 列出筆記與編號
!forget 2 · 刪除自己目前的第 2 筆，其他筆記會重新編號
!forget · 刪除自己全部的筆記
!link 或 !link 配對碼 · 跨平台共用筆記
!unlink · 停止共用，保留各自筆記
一般聊天、圖片和語音請求會傳給 OpenAI。"""
PRIVATE = {"!remember", "!memory", "!forget", "!link", "!unlink", "!status"}


@dataclass(frozen=True)
class Message:
    platform: str
    user: str
    room: str | None
    text: str
    image_url: str | None = None

    @property
    def owner(self):
        return f"{self.platform}:{self.user}"


@dataclass(frozen=True)
class Reply:
    text: str
    audio: bytes | None = None


class Sakura:
    def __init__(
        self,
        settings: Settings,
        memory: Memory,
        provider,
        clock=time.monotonic,
        on_request=None,
    ):
        self.cfg = settings
        self.memory = memory
        self.provider = provider
        self.clock = clock
        self.on_request = on_request
        self.history = {}
        self.cooldown = {}
        self.busy = set()
        self.generation = {}

    def allowed(self, m):
        if m.platform == "discord":
            users, rooms = self.cfg.discord_users, self.cfg.channels
        elif m.platform == "qq":
            users, rooms = self.cfg.qq_users, self.cfg.groups
        else:
            return False
        return m.user in users and (m.room is None or m.room in rooms)

    def reset_private(self, owner):
        if owner:
            self.history.pop((owner, None), None)
            # Invalidate outstanding private requests after a deletion or unlink.
            self.generation[owner] = self.generation.get(owner, 0) + 1

    def visible_notes(self, owner):
        """An account removed from the allowlist stops sharing its stored notes."""
        other = self.memory.partner(owner)
        if other:
            platform, _, user = other.partition(":")
            if not self.allowed(Message(platform, user, None, "")):
                return self.memory.notes(owner, include_partner=False)
        return self.memory.notes(owner)

    def private(self, owner, command, arg):
        db = self.memory
        if command == "!remember":
            return db.remember(owner, arg)
        if command == "!status":
            count = len(db.notes(owner, include_partner=False))
            pairing = "已配對" if db.partner(owner) else "未配對"
            images = "開啟" if self.cfg.images else "關閉"
            speech = "開啟" if self.cfg.speech else "關閉"
            return f"🌸 Sakura · {pairing}\n我的筆記 {count}/5\n圖片理解 {images} · AI 語音 {speech}"
        if command == "!memory":
            items, shared = [], []
            for who, note in self.visible_notes(owner):
                line = " ".join(note.splitlines())
                if who == owner:
                    items.append(f"我 {len(items) + 1} · {line}")
                else:
                    shared.append(f"配對 · {line}")
            items.extend(shared)
            return "\n".join(items) or "目前沒有筆記。"
        if command == "!link":
            return db.link(owner, arg)
        if command == "!forget":
            if arg and arg not in {"1", "2", "3", "4", "5"}:
                return "請用 !memory 查看自己的筆記編號，再輸入 !forget 編號。"
            if not db.forget(owner, int(arg) if arg else None):
                return "找不到這筆自己的筆記。請用 !memory 查看目前的編號。"
        elif arg:
            return "請單獨輸入指令。"
        other = db.partner(owner)
        self.reset_private(owner)
        self.reset_private(other)
        if command == "!forget":
            if arg:
                return f"已刪除自己的第 {arg} 筆並清除私訊短期對話。請用 !memory 查看新編號。"
            return "已清除本帳號的筆記和雙方私訊短期對話。"
        db.unlink(owner)
        return "已停止配對並清除雙方私訊短期對話。各自的筆記仍保留。"

    async def handle(self, m: Message) -> Reply | None:
        if not self.allowed(m):
            return None
        text = m.text.strip()
        pieces = text.split(maxsplit=1)
        cmd = pieces[0].lower() if pieces else ""
        arg = pieces[1] if len(pieces) > 1 else ""
        owner = m.owner
        key = owner, m.room
        now = self.clock()
        self.history = {k: v for k, v in self.history.items() if v[0] > now}
        if (m.room is not None or cmd != "!link") and self.memory.revoke_exposed_code(text):
            return Reply("偵測到配對碼，已作廢。請在私訊中用 !link 重新取得。")
        if cmd == "!help":
            return Reply(HELP)
        if cmd in PRIVATE:
            if m.room is not None:
                return Reply("請只在私訊使用記憶與配對指令。")
            return Reply(self.private(owner, cmd, arg))
        if cmd == "!clear":
            if m.room is None:
                self.reset_private(owner)
            elif owner in self.busy:
                return Reply("請等上一則回覆結束後再清除。")
            self.history.pop(key, None)
            return Reply("已清除此處的短期對話。")
        if cmd in {"!s", "!voice"}:
            text = arg
        elif m.room is not None or cmd.startswith("!"):
            return None
        if len(text) > 2000:
            return Reply("一次最多 2000 字，請分段傳送。")
        voice = cmd == "!voice"
        if voice and (not self.cfg.speech or m.image_url):
            return Reply("語音未啟用，或訊息含有圖片。語音只接受文字。")
        if m.image_url and not self.cfg.images:
            return Reply("圖片理解未啟用。")
        if not text and not m.image_url:
            return Reply(HELP) if cmd else None
        if owner in self.busy or self.cooldown.get(owner, 0) > now or len(self.busy) >= 4:
            return Reply("稍等幾秒再試喵。")
        self.busy.add(owner)
        self.cooldown[owner] = now + 3
        revision = self.generation.get(owner, 0)
        try:
            notes = [note for _, note in self.visible_notes(owner)] if m.room is None else []
            history = self.history.get(key, (0, []))[1]
            prompt = text or "請描述這張圖片。"
            async with asyncio.timeout(75):
                if self.on_request:
                    self.on_request(m.platform)
                result = await self.provider.ask(prompt, history, notes, m.image_url, voice)
            if m.room is None and revision != self.generation.get(owner, 0):
                return None
            answer = result.text.strip()
            if not answer:
                raise ValueError("Empty response")
            if len(answer) > 1750:
                answer = answer[:1749] + "…"
            self.history[key] = (self.clock() + 1800, (history + [(prompt, answer)])[-4:])
            return Reply(("AI 合成語音 · " if result.audio else "") + answer, result.audio)
        except Exception as exc:  # noqa: BLE001 - sanitize transport errors at the boundary
            logger.warning("Model request failed (%s)", type(exc).__name__)
            return Reply("這次請求失敗了。請檢查模型、額度、網路或圖片格式後再試。")
        finally:
            self.busy.discard(owner)
