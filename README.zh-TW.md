# 🌸 Sakura AI 使用指南

[English](README.md) · [MIT 授權](LICENSE) · [安全注意事項](SECURITY.md)

Sakura 是可以自己架設的 Discord 與 QQ 聊天助理。你可以在 Discord 私訊告訴她「我喜歡抹茶」，配對自己的 QQ 後，從 QQ 私訊查到同一筆偏好。群組對話只使用該使用者在該房間的短期紀錄。

## 先試一遍，不用付費

Windows 安裝 [Python 3.11 或更新版本](https://www.python.org/downloads/windows/) 後，解壓縮專案，在有 `pyproject.toml` 的資料夾開啟 PowerShell。建議用 Python 3.12。

```powershell
py -3 -m sakura --demo
```

這段示範會在本機依序模擬儲存、配對、群組查詢和解除配對。看到「這次模型可讀的筆記：無」表示群組沒有拿到私訊中的抹茶偏好。結束後不留資料。

## 第一次安裝

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

把 [OpenAI API 金鑰](https://platform.openai.com/api-keys) 填在 `OPENAI_API_KEY`。一般對話會使用另計費的 API，請先確認用量與費用。只在自己的電腦填金鑰，請勿貼進公開討論、截圖或 Git。可先設定其中一個平台，另一個平台留空。

### Discord

1. 在 [Discord Developer Portal](https://discord.com/developers/applications) 建立應用程式，在 Bot 頁面打開 **Message Content Intent**。
2. 以 bot 身分安裝到伺服器，允許查看指定頻道及傳送訊息。語音另需附加檔案權限。無須管理員權限。
3. 將 Bot Token 填到 `DISCORD_TOKEN`。在 Discord 開啟開發者模式，複製自己的使用者 ID 到 `DISCORD_USER_IDS`。要在頻道聊天，再填 `DISCORD_CHANNEL_IDS`。

### QQ

1. 另外準備相容 OneBot 11 的本機服務，例如 NapCat。請先確認帳號和平台允許此用途。啟用「正向 WebSocket 伺服器」，監聽 `127.0.0.1`，使用陣列格式訊息並設定強隨機權杖。
2. 在 `.env` 填寫 `ONEBOT_URL=ws://127.0.0.1:3001/`，連接埠依實際設定修改。把同一個權杖填入 `ONEBOT_TOKEN`。請使用可收事件及發送 API 請求的根路徑。
3. 在 `QQ_USER_IDS` 填有權使用的 QQ 號碼。要開放群聊再填 `QQ_GROUP_IDS`。只處理好友私訊及允許的群組，請勿把服務對外開放。

兩邊的 ID 清單都以英文逗號分隔。群組或頻道清單留空就只收私訊。群組內仍須符合使用者清單。

## 啟動與配對

```powershell
.\.venv\Scripts\python.exe -m sakura --check
.\.venv\Scripts\python.exe -m sakura
```

第一行只檢查設定格式。第二行才會連線。修改設定後按 Ctrl+C 停止，再執行第二行。

1. 先私訊 `!help` 測試連線，這個指令不會呼叫模型。
2. 在 Discord 私訊傳 `!remember 我喜歡抹茶`，再傳 `!link`。
3. 在五分鐘內把收到的 `!link 配對碼` 私訊給同一個 Sakura 程序的 QQ 端。請勿轉交他人，也不要貼進群組。
4. 在 QQ 私訊傳 `!memory`，應該會看到「配對 · 我喜歡抹茶」。配對會雙向分享過去及未來的筆記，兩邊的聊天紀錄仍分開。
5. 任一邊私訊傳 `!unlink` 即停止共用。各自寫下的筆記仍會保留。若要刪除所有筆記，請在兩邊分別使用 `!forget`。

## 平常怎麼用

| 指令或設定 | 用途 |
| --- | --- |
| 私訊直接輸入，群聊輸入 `!s 晚安` | 每次最多 2,000 字。每位使用者每個房間分開保留最近四輪文字，閒置 30 分鐘後失效 |
| `!clear` | 清除自己在這裡的短期對話 |
| `!remember 內容`、`!memory`、`!forget` | 只在私訊使用。每個帳號五筆，每筆 150 字。刪除筆記時會清除雙方的私訊短期對話 |
| `SAKURA_PERSONA` | 填入一行自訂個性描述，例如「用繁體中文陪我練日語，每次只出一道題」 |
| `ENABLE_IMAGES=1` | 開啟圖片理解。群聊用 `!s 這是什麼？` 加一張圖。支援指定平台圖床的 HTTPS 連結，JPEG、PNG、WebP 上限 4 MiB |
| `ENABLE_VOICE=1` | 輸入 `!voice 用日文說晚安`，收到 AI 語音與文字。QQ 端需要支援 base64 MP3 語音訊息。此版不收語音輸入 |

## 資料與故障排查

- 筆記及配對帳號 ID 存在本機 `data/sakura.sqlite3`，未加密。請限制主機及備份的存取。不要記錄密碼、金鑰或個資。
- 一般聊天時，訊息、最近對話、適用的私人筆記與選用圖片會傳給 OpenAI。已設定 `store=false`，仍適用供應商資料政策。清除本機記憶不會刪除平台上的訊息。
- 收不到回覆時，先檢查使用者 ID、頻道或群組 ID、Discord Intent 以及 OneBot 的權杖、連接埠和訊息格式。若 `!help` 正常但聊天失敗，查看主控台的 HTTP 狀態碼，確認 API 金鑰、模型權限、餘額及網路。
- 圖片或語音無法使用時，先以純文字測試，再檢查功能開關、圖床、大小及傳檔權限。不要在報錯時公開完整網址或任何憑證。
