# MyMedias Bot

Public Telegram media spoiler and converter bot (strictly for roleplay purposes).

## Features
- `/bokep`: download supported public video URLs as MP4 with selectable 360p, 480p, 720p, or best-available quality, either full-length or cropped using a user-selected start and end time.
- `/desah`: convert uploaded audio/video or supported public URLs to OGG/OPUS Voice Notes.
- `/livesex`: convert uploaded videos or supported public URLs to circular Video Notes (maximum 60 seconds), with a With Sound / Mute choice.
- `/motion`: convert uploaded videos or supported public URLs to GIF.
- `/blur`: apply Telegram's native spoiler effect to photos, videos, and animations.
- `/start` and `/menu`: interactive inline menu.
- `/help`: Prairie, I'm Lost guide.

## Deploy on Railway
1. Put `main.py`, `requirements.txt`, and `Dockerfile` in the repository root.
2. Connect the repository to your existing Railway service.
3. Set `BOT_TOKEN` in Railway Variables.
4. Deploy using the included Dockerfile.

## Optional environment variables
- `MAX_DOWNLOAD_MB` (default 100)
- `MAX_VIDEO_NOTE_SECONDS` (default 60)
- `MAX_GIF_SECONDS` (default 15)

## Important implementation notes
- URL fetching uses yt-dlp and only works with supported public sources accessible without bypassing access controls.
- Temporary conversion/download files are deleted after each job.
- Blur reuses Telegram file IDs and does not download the media to the user's device.
- Video Note sound is encoded as AAC when With Sound is selected. Telegram client playback compatibility should be tested after deployment; Mute Version is also available.
- Telegram Bot API file-size and media constraints apply. App-side limits do not override Telegram's limits.
- This bot does not bypass logins, paywalls, DRM, private-account restrictions, or other access controls.
- Users should only process media they own or have permission to download and share. Intimate content is for consenting adults only.

## MP4 crop input
After sending a supported public video URL in `/bokep`, choose the resolution (360p, 480p, 720p, or Best Available), then choose **Full Video** or **Crop a Clip**. For cropping, send `START-END`, for example `00:30-01:45` (minutes:seconds), `01:02:10-01:03:20` (hours:minutes:seconds), or `45-105` (seconds). The bot checks the selected range against the source duration and exports the selected segment as MP4.
