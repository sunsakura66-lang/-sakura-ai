# Security and data handling · 安全與資料處理

## Report privately · 私下通報

If notes reach an unintended recipient, stop the bot. Keep a minimal local record of the version, affected feature and steps using fictional data. Use **Security → Report a vulnerability** on GitHub if available. Otherwise open an issue asking only for a private reporting channel. Leave technical details and personal data out of public reports.

若私人筆記傳給錯誤對象，請先停止機器人。記下版本和能用虛構資料重現的步驟。若 GitHub 有「Report a vulnerability」功能，請用它私下通報。若沒有，請只在 Issue 詢問私人聯絡方式。勿公開漏洞細節、聊天內容、設定檔或畫面截圖。

## Protect the installation · 保護本機資料

| Area | What to protect |
| --- | --- |
| Credentials · 憑證 | Restrict access to the working directory and its `.env`. Windows installer users should protect `%LOCALAPPDATA%\SakuraAI\workspace`. 金鑰外洩時請立即撤銷、換新，再清理外洩副本。 |
| Control panel · 控制面板 | Keep the local panel on loopback. Treat its launch URL and session token as secrets. 勿分享啟動網址、瀏覽器畫面或開放對外存取。 |
| Platforms · 平台 | Use a dedicated Discord bot with minimal permissions. Trust only a local OneBot service that reports identities accurately. 僅允許指定帳號及房間，並限制 OneBot 只在本機監聽。 |
| Pairing · 配對 | Pair accounts you control. A code grants access to existing and future notes. If exposed, send `!unlink` in a DM to revoke your pending code or stop sharing. 配對碼僅限私訊，勿轉交他人。 |
| Storage · 儲存 | Notes and IDs are in a local plaintext SQLite database. Protect journals and backups too. 本機刪除或取消配對無法收回其他平台或服務已收到的內容。 |

Before enabling a room, explain what the bot sends to the model provider and get participants’ consent. Keep media off when unnecessary and monitor API usage. Treat generated replies as untrusted.

在群組啟用前，先告知參與者訊息、相關上下文及選用圖片的處理方式並取得同意。一般對話、圖片理解與語音回覆可能產生 API 費用。請勿用筆記保存機密資料。
