# Sakura AI

**A self-hosted Discord and QQ companion with opt-in, cross-platform notes.**

[繁體中文安裝指南](README.zh-TW.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT](LICENSE)

Tell Sakura in a Discord DM that you like matcha. Pair your own QQ account by private message and ask for a drink suggestion there. Your notes follow you. The group chat never receives those notes from Sakura's memory store.

**48-second demo** · [Download 1080p](https://github.com/sunsakura66-lang/-sakura-ai/raw/refs/heads/main/docs/Sakura_AI_Demo_1080p.mp4) · [Download 720p](https://github.com/sunsakura66-lang/-sakura-ai/raw/refs/heads/main/docs/Sakura_AI_Demo_720p.mp4) · Traditional Chinese with optional English subtitles

[![Sakura saves a matcha preference on Discord and retrieves it in a paired QQ chat](docs/demo-preview.webp)](https://github.com/sunsakura66-lang/-sakura-ai/raw/refs/heads/main/docs/Sakura_AI_Demo_1080p.mp4)

The video shows the local panel and an offline simulation of the Discord and QQ chats. It covers pairing, group privacy, and how to turn on image input and voice replies.

Try the pairing flow offline with **Python 3.11+**. Run this from the project root. No credentials, installed packages or network access needed.

```sh
python -m sakura --demo
```

![Sakura AI local control panel with setup, offline demo and connection status](docs/panel.webp)

## Local control panel

**[Windows x64 installer and checksums](https://github.com/sunsakura66-lang/-sakura-ai/releases) · [Try the field test](docs/field-test.md) · [Report feedback](https://github.com/sunsakura66-lang/-sakura-ai/issues/new/choose)**

On Windows 10 or 11 x64, compare the downloaded installer's SHA-256 with the release checksum before opening it. The installer is unsigned. It installs for the current user and includes Python. Start **Sakura AI** from the Start menu. Keep the console open. The local panel opens in your default browser. Use **EN** for English.

1. Try the offline notes demo. It uses synthetic accounts in memory.
2. Open Settings. Enter the API key, one or both platform credentials and the user IDs allowed to chat. Save. Use **Check connections** to check text model visibility, Discord bot identity and OneBot login info. No chat or model generation is sent during this check.
3. Start the bot and send `!help` in a DM. An online indicator measures the adapter connection. Test actual delivery separately.
4. The power icon stops both the panel and the bot. Closing the tab alone leaves them running. Use Ctrl+C in the console if you lose access.

The installer keeps `.env` and the SQLite data under `%LOCALAPPDATA%\SakuraAI\workspace`, separate from the application. Uninstalling preserves them. For source installs the default workspace is the current directory. Do not share your panel URL. It contains a private session token. The panel never displays stored keys, but the local files are unencrypted.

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

Now run `python -m sakura --panel` for the graphical setup. For a headless host use `python -m sakura --panel --no-browser` on the same machine and keep the printed address private. The server listens only on IPv4 loopback. Process environment variables override the file and are read-only in the panel.

Alternatively, edit `.env` locally. Add an [OpenAI API key](https://platform.openai.com/api-keys), then configure one or both adapters. Use comma-separated numeric IDs without mentions. Each enabled platform requires an explicit user list. Empty room lists enable **DM-only** operation.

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
| `!status` | DM only. Show pairing, your note count and media options. |
| `!forget 1` | DM only. Delete your first note. Check the new numbering after deletion. |
| `!forget` | DM only. Delete notes written by the current account and clear both DM contexts. Run on both accounts to remove both sets. |

Set `SAKURA_PERSONA` to customize the character. For images, enable `ENABLE_IMAGES=1` and attach a single JPEG, PNG or WebP up to 4 MiB. Only supported Discord and QQ HTTPS media hosts are accepted. Attachments with unsupported URLs or formats may fail. Use `ENABLE_VOICE=1` for spoken replies. The models and voice are configurable in [.env.example](.env.example).

## Privacy and limitations

Sakura sends the current question, recent text context, applicable notes and optional image to OpenAI with `store=false`. This setting does not guarantee zero provider retention. Review [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data). Commands for managing notes and links run locally. The SQLite database stores notes and account IDs in plaintext. Protect the host and backups. Clearing local data cannot retract messages already sent to a provider or platform.

One model request per sender at a time, a three-second cooldown and a four-request global concurrency cap help control traffic. These are not a spending cap. The adapters do not relay chats across networks. Audio is output only. There is no microphone listener, background import of old chats or synced message archive.

## Development

Run `python -m unittest discover -s tests -v` after installing dependencies. Tests run with simulated Discord events and loopback HTTP and WebSocket servers. They do not verify live credentials or platform delivery. See [CONTRIBUTING.md](CONTRIBUTING.md) for a manual smoke test.

Protocol references: [Discord intents](https://discordpy.readthedocs.io/en/stable/intents.html) · [OneBot 11](https://github.com/botuniverse/onebot-11) · [Vision](https://developers.openai.com/api/docs/guides/images-vision) · [Voice](https://developers.openai.com/api/docs/guides/audio-chat-completions).
