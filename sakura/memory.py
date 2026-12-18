"""Only explicit notes and consent links are durable. Never persist pairing codes."""

import secrets
import sqlite3
import time
from pathlib import Path


class Memory:
    def __init__(self, path=":memory:", clock=time.monotonic):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.conn = sqlite3.connect(path)
        self.conn.executescript("""
            PRAGMA secure_delete=ON;
            CREATE TABLE IF NOT EXISTS notes(
                id INTEGER PRIMARY KEY, owner TEXT NOT NULL, body TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS by_owner ON notes(owner);
            CREATE TABLE IF NOT EXISTS links(
                discord TEXT PRIMARY KEY, qq TEXT UNIQUE NOT NULL
            );
        """)
        self.clock = clock
        self.pending = {}

    def close(self):
        self.conn.close()

    def partner(self, owner):
        row = self.conn.execute(
            "SELECT discord,qq FROM links WHERE discord=? OR qq=?", (owner, owner)
        ).fetchone()
        if row:
            return row[1] if row[0] == owner else row[0]
        return None

    def notes(self, owner, *, include_partner=True):
        return self.conn.execute(
            "SELECT owner,body FROM notes WHERE owner IN (?,?) ORDER BY id",
            (owner, self.partner(owner) if include_partner else None),
        ).fetchall()

    def remember(self, owner, body):
        if not 1 <= len(body) <= 150:
            return "用法：!remember 內容（1–150 字）"
        with self.conn:
            count = self.conn.execute(
                "SELECT COUNT(*) FROM notes WHERE owner=?", (owner,)
            ).fetchone()[0]
            if count >= 5:
                return "這個帳號已存 5 筆。先用 !memory 查看編號，再用 !forget 編號 刪除一筆。"
            self.conn.execute("INSERT INTO notes(owner,body) VALUES (?,?)", (owner, body))
        return "記住了 🌸 用 !memory 查看。"

    def forget(self, owner, number=None):
        """Select within the caller's notes only. Never expose global row IDs."""
        with self.conn:
            if number is None:
                self.conn.execute("DELETE FROM notes WHERE owner=?", (owner,))
                return True
            if not 1 <= number <= 5:
                return False
            removed = self.conn.execute(
                """DELETE FROM notes WHERE owner=? AND id=(
                       SELECT id FROM notes WHERE owner=? ORDER BY id LIMIT 1 OFFSET ?
                   )""",
                (owner, owner, number - 1),
            )
            return removed.rowcount == 1

    def revoke_exposed_code(self, text):
        """An accidentally pasted pending code must not reach a model or be reused."""
        now = self.clock()
        exposed = False
        for owner, (token, expiry) in list(self.pending.items()):
            if expiry <= now:
                del self.pending[owner]
            elif token in text:
                del self.pending[owner]
                exposed = True
        return exposed

    def link(self, owner, code):
        now = self.clock()
        self.pending = {k: v for k, v in self.pending.items() if v[1] > now}
        if self.partner(owner):
            return "已配對。如要解除，請用 !unlink。"
        if not code:
            token = secrets.token_urlsafe(18)
            self.pending[owner] = (token, now + 300)
            return (
                f"請在你自己的另一平台私訊輸入 !link {token}\n"
                "限 5 分鐘、一次有效。將互相分享既有及未來筆記。不要把配對碼交給別人。"
            )
        for other, (token, _) in list(self.pending.items()):
            if (
                other.partition(":")[0] == owner.partition(":")[0]
                or not code.isascii()
                or not secrets.compare_digest(token, code)
            ):
                continue
            if self.partner(other):
                break
            discord, qq = sorted([owner, other])
            with self.conn:
                self.conn.execute("INSERT INTO links VALUES (?,?)", (discord, qq))
            self.pending.pop(owner, None)
            del self.pending[other]
            return "配對成功。雙方的私人筆記已共用，聊天歷史仍各自獨立。"
        return "配對碼無效、過期或來自同一平台。"

    def unlink(self, owner):
        self.pending.pop(owner, None)
        other = self.partner(owner)
        with self.conn:
            self.conn.execute("DELETE FROM links WHERE discord=? OR qq=?", (owner, owner))
        return other
