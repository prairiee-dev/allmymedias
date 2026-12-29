# All My Medias Bot — V5.3 X Rebuild

Telegram media converter/downloader. Built for Railway using Docker.

## What's new in V5.3

### X downloader: multi-engine extraction

For X/Twitter URLs, the bot now tries these engines in order:

1. **FxTwitter API v2 direct media** — reads the post metadata and selects an available MP4 variant by requested resolution/bitrate.
2. **gallery-dl fallback** — configured to include retweets and quoted posts, and to hand video streams to yt-dlp when needed.
3. **yt-dlp fallback** — uses the current stable release and retries extractor, HTTP, and fragmented downloads.

For non-X public URLs, yt-dlp remains the general-purpose downloader.

The X extractor supports public posts where the upstream service exposes accessible media. It cannot guarantee every X post: private, deleted, age/region-restricted, login-only, DRM-protected, unavailable, or rate-limited content may still fail. Reposts/quotes are attempted through gallery-dl, but upstream API changes can affect coverage.

### Other retained features

- Bokep: MP4 download, resolution choices, full video or time-range crop.
- Desah: audio extraction to Telegram voice note.
- Live Sex: video to circular Telegram Video Note (maximum 60 seconds).
- Motion: video to GIF.
- Blur: Telegram spoiler effect for supported uploaded media.

## Railway deployment

1. Replace the project files in GitHub with the contents of this folder.
2. In Railway, set `BOT_TOKEN` to the fresh token from BotFather.
3. Ensure the Railway service has **one replica/instance only** because this bot uses Telegram long polling. Multiple instances with the same token cause `409 Conflict` polling errors.
4. Redeploy and wait for the deployment to become active.

Do not put the Telegram bot token in source code, README, logs, or chat messages. Keep it only in Railway Variables.

## Environment variables

- `BOT_TOKEN` — required.
- `MAX_DOWNLOAD_MB` — maximum download size; default `100`.
- `MAX_VIDEO_NOTE_SECONDS` — Video Note duration; default `60`.
- `MAX_GIF_SECONDS` — GIF duration; default `15`.

## Runtime

- Python 3.12
- FFmpeg / ffprobe
- python-telegram-bot
- httpx
- yt-dlp 2026.12.12
- gallery-dl 1.32.23

Temporary media is stored in temporary directories and removed after processing.

## Notes

- Resolution selection is a maximum-height preference, not a guarantee that X provides that exact resolution.
- Direct X media extraction prefers MP4 variants; HLS or unusual streams fall through to gallery-dl/yt-dlp.
- Crop happens after the source media is downloaded.
- Only download and share content you own or are authorized to access. The bot does not bypass authentication, privacy settings, DRM, or access controls.


## V5.4 deployment verification

On startup, Railway Logs must show:
`All My Medias Bot build=5.4-X-ROUTING is starting.`

When an X URL is processed, logs should show attempts through FxTwitter and
gallery-dl before the yt-dlp fallback if earlier extractors fail. HTTP request
URLs are suppressed so Telegram bot tokens are not printed in routine logs.

Keep exactly one Railway replica/instance running for Telegram long polling.
Set `BOT_TOKEN` in Railway Variables; do not put the token in source files.
