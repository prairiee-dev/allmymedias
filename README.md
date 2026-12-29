# All My Medias Bot

A public Telegram bot for media spoiler and conversion.

## Features
- `/blur`: spoiler Telegram photos, videos, and animations using Telegram `file_id`.
- `/desah`: convert uploaded audio/video or supported public URLs to OGG/OPUS voice notes.
- `/livesex`: convert uploaded videos or supported public URLs to circular Telegram video notes.
- `/motion`: convert uploaded videos or supported public URLs to GIF.
- `/start` and `/menu`: interactive inline keyboard.
- Slash commands are available for each feature.

## Railway deployment
1. Push `main.py`, `requirements.txt`, and `Dockerfile` to the root of a GitHub repository.
2. Create a Railway project from that GitHub repository.
3. Add `BOT_TOKEN` in Railway > service > Variables.
4. Deploy. Railway will use the Dockerfile, which installs FFmpeg and Python dependencies.

## Optional environment variables
- `MAX_DOWNLOAD_MB`: maximum input/download size in MB (default 100).
- `MAX_MEDIA_SECONDS`: maximum video-note output duration in seconds (default 60).
- `MAX_GIF_SECONDS`: maximum GIF output duration in seconds (default 15).

## Important notes
- Conversion downloads files to temporary server storage. Temporary files are deleted after each job.
- Blur reuses Telegram `file_id`; no manual download to the user's device is required.
- URL conversion uses yt-dlp and only works for sources it supports and can access. It does not bypass logins, paywalls, DRM, private-account restrictions, or other access controls.
- Use only media you have permission to download and process.
- Video notes are center-cropped to a square. GIF conversion is limited to 15 seconds by default to control file size.
