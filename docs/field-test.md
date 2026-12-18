# Try Sakura · Sakura 測試指南

A single observation is useful. Choose one path below. Report only what you personally observed. 歡迎只測一個平台或一項功能，未測項目請直接註明。

[Setup](../README.md) · [繁體中文安裝](../README.zh-TW.md) · [Safety · 安全](../SECURITY.md)

## 1. Offline · 離線

From the source directory run `python -m sakura --demo`. Look for the test note to appear in a paired DM and disappear after unlinking. Label this **simulation**. It does not confirm delivery to either platform.

在原始碼目錄執行上述指令，確認配對後能讀到模擬筆記，解除後另一端讀不到。這項測試不會連到 Discord、QQ 或模型服務。

## 2. Live setup · 實際連線準備

- Use a separate test workspace and fresh database. Pair only your own test accounts, both on one Sakura instance. Use a private room with consenting participants.
- Start with images and voice off. Check the no-model cases first. The optional media and chat cases below can incur API charges.
- Check delivery in the receiving client. Record the case ID, platform and outcome. A green connection indicator alone cannot confirm delivery.

使用獨立測試目錄與空白資料庫，只配對自己的測試帳號。兩個平台應連到同一個 Sakura 程序。只在參與者同意的私人測試房間使用。先關閉圖片與語音。請從接收端確認有沒有收到內容，分平台記錄結果。

## 3. Routing and notes · 傳送與筆記

These commands do not call the model. 以下指令不會呼叫模型。

| ID | Try · 操作 | Expected · 預期 |
| --- | --- | --- |
| R1 | DM `!help` and `!status` as an allowed user on each platform. 兩邊分別私訊。 | Help and local status arrive in each DM. 各自收到說明與狀態。 |
| R2 | Send `!help` from an unlisted test account or in an unlisted room. 使用未授權帳號或房間。 | No reply. 沒有回覆。 |
| N1 | DM `!remember Test A` on Discord and `!remember Test B` on QQ. Run `!memory` in each DM. 各自新增並查看筆記。 | Each account sees only its own note. 兩邊分開。 |
| N2 | DM `!link` on Discord. Within five minutes privately send the returned command to Sakura on QQ. Check `!memory` on both. 五分鐘內用 QQ 私訊完成配對。 | Both notes appear in both DMs. 雙方皆能查看兩筆。 |
| N3 | In an allowed group on each platform, send `!memory`. 在允許的群組查詢。 | Sakura directs you to DM and shows no notes. 只提示私訊，未顯示筆記。 |
| N4 | Restart Sakura with the same database. Check `!memory` in both DMs. 重啟後再查詢。 | Pairing and notes persist. 配對及筆記仍在。 |
| N5 | In the Discord DM, run `!forget 1` after confirming that note 1 is Test A. Check both DMs again. 確認編號再單筆刪除。 | Only Test B remains. 只剩 QQ 的 Test B。 |
| N6 | DM `!unlink` on either side and check both DMs. 解除配對再查詢。 | Discord has no notes. QQ retains Test B. Discord 看不到 QQ 的筆記。 |

**If private data appears in a group, stop the bot and follow [SECURITY.md](../SECURITY.md).** 若筆記外洩，請停止機器人並私下通報。

## 4. Optional billable checks · 選做，可能產生 API 費用

Wait for each reply and allow at least three seconds between requests. Try the cases separately on Discord and QQ. 每次等待回覆，兩次請求至少相隔三秒。分別記錄 Discord 和 QQ 的實際結果。

| ID | Try · 操作 | Discord | QQ via OneBot 11 |
| --- | --- | --- | --- |
| C1 | In an allowed test room send `Hello`, then `!s Hello`. 先傳純文字，再加指令。 | Only the second message gets a reply. 只回第二則。 | Only the second message gets a reply. 只回第二則。 |
| I1 | Enable images. Attach a small PNG of a red circle with `!s Describe the shape`. 開啟圖片理解並傳送紅圓形測試圖。 | Check image description in channel. 檢查頻道回覆。 | Check image description in group. 檢查群組回覆。 |
| V1 | Enable voice. Send `!voice Say hello`. 開啟語音並輸入指令。 | Check the transcript and play the MP3. 確認文字並播放 MP3 附件。 | Check the transcript and play the voice message. 確認文字並播放語音訊息。 |

For I1, distinguish a missing reply from an inaccurate description. For V1, report separately if text arrives but audio fails. Discord needs Attach Files permission. QQ needs a bridge that accepts base64 MP3 record segments.

圖片請區分「未收到」與「描述有誤」。語音若只收到文字，請單獨註明。Discord 需有附加檔案權限，QQ 服務需支援 base64 MP3 語音訊息。

## 5. Finish and share · 清理與回報

Unlink the test accounts, then use `!forget` in each test DM **only if all notes there are disposable**. Disable optional features, stop the test bot and remove test access.

先解除測試配對。確定只有測試資料時，才在雙方私訊分別執行 `!forget` 清空各自的筆記。關閉選用功能、停止測試程序並移除測試權限。

In **Issues → New issue**, choose **User feedback** or **Bug report**. Include versions, the case ID, steps and what arrived. Describe observations using aliases. Omit IDs, tokens, full URLs, screenshots, transcripts and raw logs.

請在 Issues 回報版本、測試編號、步驟和接收端結果。使用代稱，移除帳號識別碼、權杖、完整網址、截圖、對話及原始紀錄。

| Case · 編號 | Mode · 模擬或實測 | Platform · 平台 | Outcome · 通過、失敗或略過 | Observations · 說明 |
| --- | --- | --- | --- | --- |
|  |  |  |  |  |
