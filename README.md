# 🌸 Sakura AI

**A self-hosted Discord and QQ companion with opt-in, cross-platform notes.**

[繁體中文安裝指南](README.zh-TW.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT](LICENSE)

Tell Sakura in a Discord DM that you like matcha. Pair your own QQ account by private message and ask for a drink suggestion there. Your notes follow you. The group chat never receives those notes from Sakura's memory store.

Try the pairing flow offline with **Python 3.11+**. Run this from the project root. No credentials, installed packages or network access needed.

```sh
python -m sakura --demo
```

## What runs where

| Component | Behavior |
| --- | --- |
| Discord | Bot account, DMs and selected channels. Bot and webhook messages are ignored. |
| QQ | Local OneBot 11 forward WebSocket with array messages, friend DMs and selected groups. Requires a separate compatible bridge. |
| Short context | Four recent text exchanges per platform, sender and room, in memory. Ignored after 30 minutes of inactivity and pruned on subsequent messages. |
| Notes | Up to five explicit notes per account in local SQLite. Pairing shares notes in DMs only. No automatic matching by name or ID. |
| OpenAI | Responses API for text and optional images. Audio Chat Completions for optional spoken replies with a transcript. API usage is billed separately. |

This is an independent project. Only connect services you are authorized to use and follow the rules of each platform. Tell participants how messages are processed before enabling a room.

## Start a bot

On Windows, see [PowerShell instructions](README.zh-TW.md). On macOS or Linux, from the project directory run:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
cp -n .env.example .env
```

Edit `.env` locally. Add an [OpenAI API key](https://platform.openai.com/api-keys), then configure one or both adapters. Use comma-separated numeric IDs without mentions. Each enabled platform requires an explicit user list. Empty room lists enable **DM-only** operation.

### Discord

1. In the [Developer Portal](https://discord.com/developers/applications), create an application and a bot. Enable **Message Content Intent** on the Bot page.
2. Install it in your server with the bot scope and permission to view the selected channel and send messages. Enable Attach Files for voice. No administrator permission is needed.
3. Copy the bot token to `DISCORD_TOKEN`. With Discord Developer Mode enabled, copy your user ID to `DISCORD_USER_IDS` and optionally set `DISCORD_CHANNEL_IDS`. The user check applies inside channels too.

### QQ / OneBot 11

1. Provide a trusted local OneBot 11 bridge such as NapCat. Configure its **WebSocket server** on loopback, set an access token and select array-format messages. Use the combined event/API endpoint at the root path.
2. Set `ONEBOT_URL=ws://127.0.0.1:3001/` (adjust port), `ONEBOT_TOKEN`, `QQ_USER_IDS` and optionally `QQ_GROUP_IDS`. Sakura connects outward with a Bearer header. Keep the bridge private.
3. Run both platforms in one Sakura process for pairing. The bridge must support record segments with base64 MP3 for spoken replies.

### Verify and run

```sh
python -m sakura --check
python -m sakura
```

The check validates local configuration only. DM `!help` to verify routing without a model call. Then try a short message. Stop with Ctrl+C. Restart after changing settings.

## Commands

| Send | Result |
| --- | --- |
| `!help` | List commands in Traditional Chinese. |
| `!s hello` | Chat in an allowed room. In a DM, plain text works too. |
| `!voice Say good morning` | Request a short AI-generated voice reply. Text input only. |
| `!clear` | Clear your short context in this room. |
| `!remember I like matcha` | DM only. Save one note, up to 150 characters. |
| `!memory` | DM only. Review your own and linked notes. |
| `!link` then `!link CODE` | DM only. Enter the single-use code on your other platform within five minutes. Both accounts share all existing and future notes. Never share the code with others. |
| `!unlink` | DM only. Stop sharing, revoke your pending code and clear both DM contexts. Each account keeps its own notes. |
| `!forget` | DM only. Delete notes written by the current account and clear both DM contexts. Run on both accounts to remove both sets. |

Set `SAKURA_PERSONA` to customize the character. For images, enable `ENABLE_IMAGES=1` and attach a single JPEG, PNG or WebP up to 4 MiB. Only supported Discord and QQ HTTPS media hosts are accepted. Attachments with unsupported URLs or formats may fail. Use `ENABLE_VOICE=1` for spoken replies. The models and voice are configurable in [.env.example](.env.example).

## Privacy and limitations

Sakura sends the current question, recent text context, applicable notes and optional image to OpenAI with `store=false`. This setting does not guarantee zero provider retention. Review [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data). Commands for managing notes and links run locally. The SQLite database stores notes and account IDs in plaintext. Protect the host and backups. Clearing local data cannot retract messages already sent to a provider or platform.

One model request per sender at a time, a three-second cooldown and a four-request global concurrency cap help control traffic. These are not a spending cap. The adapters do not relay chats across networks. Audio is output only. There is no microphone listener, background import of old chats or synced message archive.

## Development

Run `python -m unittest discover -s tests -v` after installing dependencies. Tests run with simulated Discord events and loopback HTTP and WebSocket servers. They do not verify live credentials or platform delivery. See [CONTRIBUTING.md](CONTRIBUTING.md) for a manual smoke test.

Protocol references: [Discord intents](https://discordpy.readthedocs.io/en/stable/intents.html) · [OneBot 11](https://github.com/botuniverse/onebot-11) · [Vision](https://developers.openai.com/api/docs/guides/images-vision) · [Voice](https://developers.openai.com/api/docs/guides/audio-chat-completions).
