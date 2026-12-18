# Sakura AI 0.2.0 · Local control panel

Sakura links private notes across Discord and QQ only when you pair your accounts. Run the offline demo to see how notes stay out of group conversations.

**Windows 10/11 x64** · Download `Sakura-AI-Setup-0.2.0.exe` below and compare its SHA-256 with `SHA256SUMS.txt`. This is an unsigned, per-user build. It includes Python. Start Sakura AI from the Start menu and keep its console open. The panel opens in your default browser. Select **EN** for English.

**Windows 繁體中文** · 下載下方的安裝程式，核對 SHA-256 後再開啟。此版本未簽章，已包含 Python。從開始功能表啟動 Sakura AI，保留主控台視窗。選「離線體驗」就能試用，無須金鑰。請用右上角電源鍵結束程式。

- Start, stop and configure the bot in a local browser tab. See platform status and request counts.
- Check model access and bot identity without sending a chat message.
- DM `!status` for local status. Use `!memory` then `!forget 1` to delete a single note.
- No automatic import of prior chats. The installer preserves your local data on uninstall. Back up the workspace securely before upgrades.

Other systems can run `python -m pip install .` then `python -m sakura --panel` in a Python 3.11+ virtual environment. Real chat requires separately billed OpenAI API access and a Discord bot or local OneBot 11 bridge. Live delivery with your accounts still needs verification.

[繁體中文指南](https://github.com/sunsakura66-lang/-sakura-ai/blob/v0.2.0/README.zh-TW.md) · [Field test / 實測](https://github.com/sunsakura66-lang/-sakura-ai/blob/v0.2.0/docs/field-test.md) · [Report feedback / 使用回饋](https://github.com/sunsakura66-lang/-sakura-ai/issues/new/choose)
