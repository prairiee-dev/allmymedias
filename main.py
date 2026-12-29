import asyncio
import logging
import os
import re
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import httpx

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("allmymediasbot")
BUILD_VERSION = "5.4-X-ROUTING"
# Telegram API URLs contain the bot token; never print request URLs to Railway logs.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
MAX_DOWNLOAD_MB = int(os.environ.get("MAX_DOWNLOAD_MB", "100"))
MAX_DOWNLOAD_BYTES = MAX_DOWNLOAD_MB * 1024 * 1024
MAX_VIDEO_NOTE_SECONDS = int(os.environ.get("MAX_VIDEO_NOTE_SECONDS", "60"))
MAX_GIF_SECONDS = int(os.environ.get("MAX_GIF_SECONDS", "15"))

FFMPEG_BIN = shutil.which("ffmpeg") or "ffmpeg"
YTDLP_BIN = shutil.which("yt-dlp") or "yt-dlp"

INTRODUCTION = (
    "Sex with spice!\n\n"
    "Your NSFW-friendly media censor and converter. Blur your photos, videos, "
    "and GIFs before sending them into the wild. You can also convert your "
    "videos (MP4) from X or any sources to GIFs, Voice Notes, and Video Notes. "
    "Made for your spicy exchanges!\n\n"
    "Lovingly developed and builth by @chavngmin (Prairie).\n"
    "GitHub: prairiee-dev (<3)\n\n"
    "Selamat etot ❤️"
)

HELP_TEXT = """Well, well, look who's lost. :p

Don't worry, cayang. Prairie's got you.

Here's a guide to help you get around. Read carefully and let's get naughty (responsibly). ❤️

━━━━━━━━━━━━━━

**01. DESAH 🎙**
_Turn your media into a Voice Note._

Send or forward an audio/video file, or provide a supported public URL.

I'll extract the audio and turn it into a Telegram Voice Note.

**What works:**
• MP4 and supported video formats.
• Audio files with an audio track.
• Supported public video URLs.

**What doesn't:**
• Videos without audio.
• Unsupported or inaccessible URLs.
• Private content requiring account access.

━━━━━━━━━━━━━━

**02. LIVE SEX 🔴**
_Turn your video into a circular Video Note._

Send a video or provide a supported public URL.

I'll crop it into a square and turn it into a Telegram Video Note.

**A little heads-up:**
• Video Notes can be up to 60 seconds. If processing fails, make sure your source video is no longer than 60 seconds.
• The video is center-cropped into a square.
• Choose With Sound or Mute before sending your media.

━━━━━━━━━━━━━━

**03. MOTION 🎞**
_Turn your video into a GIF._

Send or forward a video, or provide a supported public URL.

I'll make a looping GIF out of it.

**The little rules:**
• Maximum 15 seconds by default.
• Output is optimized at 10 FPS.
• Resolution is limited to 480 pixels wide.
• GIFs can become large, so keep your clips short.

━━━━━━━━━━━━━━

**04. BLUR 🙈**
_Put a spoiler over your media._

Send or forward:
• Photos.
• Videos.
• GIFs.

I'll send the media back with Telegram's native spoiler effect.

**Important:** This feature currently works with media sent directly to the bot, not external URLs.

━━━━━━━━━━━━━━

**05. BOKEP 🍿**
_Download public videos as MP4._

Drop a supported public video URL, especially from X.

You can download the full video as MP4 or choose a specific start and end time to crop a clip.

**What works:**
• Public X posts with accessible video.
• Other public sources supported by yt-dlp.
• Directly accessible video pages.

**What doesn't:**
• Private accounts.
• Login-required content.
• Deleted or unavailable posts.
• DRM-protected or restricted content.
• Unsupported websites.

━━━━━━━━━━━━━━

**A FEW NOTES.**

♡ Maximum input size is controlled by the bot's server configuration. Telegram's standard Bot API also imposes file transfer limits.

♡ Long videos and large files may take longer to process.

♡ Conversion requires temporary server storage. Files are automatically removed after processing.

♡ This bot does not bypass private-account restrictions or access controls.

♡ Only process content you own or have permission to download and share. All users must be adults when using this bot for intimate content.

♡ Spoiler means visual concealment, not encryption or guaranteed privacy.

━━━━━━━━━━━━━━

**STILL LOST?**

Just send /start to come back home.

Or drop by @chavngmin (send me abs or dick pictures to boost me — only if you're an adult and comfortable sharing).

With love (and questionable intentions),
Prairie ❤️
"""


def menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Bokep 🍿", callback_data="mode:bokep")],
        [
            InlineKeyboardButton("Desah 🎙", callback_data="mode:desah"),
            InlineKeyboardButton("Live Sex 🔴", callback_data="mode:livesex"),
        ],
        [
            InlineKeyboardButton("Motion 🎞", callback_data="mode:motion"),
            InlineKeyboardButton("Blur 🙈", callback_data="mode:blur"),
        ],
        [InlineKeyboardButton("Prairie, I'm Lost 💌", callback_data="mode:help")],
    ])


def livesex_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("With Sound 🔊", callback_data="livesex:sound"),
        InlineKeyboardButton("Mute Version 🤫", callback_data="livesex:mute"),
    ]])


def bokep_quality_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("360p", callback_data="bokepq:360"), InlineKeyboardButton("480p", callback_data="bokepq:480")],
        [InlineKeyboardButton("720p", callback_data="bokepq:720"), InlineKeyboardButton("Best Available", callback_data="bokepq:best")],
    ])


def bokep_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("Full Video 📼", callback_data="bokep:full"),
        InlineKeyboardButton("Crop a Clip ✂️", callback_data="bokep:crop"),
    ]])


def parse_timestamp(value: str) -> float:
    value = value.strip()
    if not value:
        raise ValueError("Timestamp kosong.")
    parts = value.split(":")
    if not all(part.isdigit() for part in parts):
        raise ValueError("Gunakan angka untuk timestamp.")
    if len(parts) == 1:
        return float(parts[0])
    if len(parts) == 2:
        minutes, seconds = map(int, parts)
        if seconds >= 60:
            raise ValueError("Bagian detik harus di bawah 60.")
        return float(minutes * 60 + seconds)
    if len(parts) == 3:
        hours, minutes, seconds = map(int, parts)
        if minutes >= 60 or seconds >= 60:
            raise ValueError("Format jam:menit:detik tidak valid.")
        return float(hours * 3600 + minutes * 60 + seconds)
    raise ValueError("Format waktu tidak dikenali.")


def is_http_url(value: str) -> bool:
    try:
        parsed = urlparse(value.strip())
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
    except Exception:
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.clear()
    await update.effective_message.reply_text(
        INTRODUCTION + "\n\nChoose your service, darling :p",
        reply_markup=menu_keyboard(),
        disable_web_page_preview=True,
    )


async def show_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.clear()
    await update.effective_message.reply_text(
        "Choose your service, darling :p",
        reply_markup=menu_keyboard(),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(HELP_TEXT, parse_mode="Markdown")


async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "All My Medias Bot\n"
        "Lovingly developed and builth by @chavngmin (Prairie).\n"
        "GitHub: prairiee-dev (<3)"
    )


async def select_mode(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    mode: str,
) -> None:
    context.user_data["mode"] = mode
    context.user_data.pop("livesex_audio", None)
    context.user_data.pop("bokep_url", None)
    context.user_data.pop("bokep_waiting_range", None)
    context.user_data.pop("bokep_quality", None)

    prompts = {
        "desah": (
            "Ooh, wanna hear something? :p\n\n"
            "Send or forward your video, audio, or a public link. "
            "I'll turn the audio into a Voice Note for you."
        ),
        "livesex": (
            "Feeling a bit too expressive? :p\n\n"
            "Send or forward your video, or drop a public link. "
            "I'll turn it into a lovely little circular Video Note.\n\n"
            "Video Notes can be up to 60 seconds. If it fails, make sure your video is no longer than 60 seconds.\n\n"
            "How would you like it, darling?"
        ),
        "motion": (
            "Let's make it move, shall we? :p\n\n"
            "Send or forward a video, or drop a public link. "
            "I'll turn your favorite porns into a GIF."
        ),
        "blur": (
            "Oh, someone's got something to hide? 👀\n\n"
            "Send or forward your photo, video, or GIF. "
            "I'll put a bit of spoiler over it."
        ),
        "bokep": (
            "OHH, now we're talking. :p\n\n"
            "Kirim atau forward link bokepnya dulu, bb. Kalau dari X, lebih bagus lagi!\n\n"
            "Make sure the account is public, yaa. No private accounts, no login-required "
            "links, and no inaccessible posts. Setelah link dikirim, kamu bisa pilih resolusi, "
            "download full video, atau crop bagian tertentu menjadi MP4."
        ),
    }

    reply_markup = livesex_keyboard() if mode == "livesex" else None
    await update.effective_message.reply_text(
        prompts[mode],
        reply_markup=reply_markup,
    )


async def desah_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await select_mode(update, context, "desah")


async def livesex_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await select_mode(update, context, "livesex")


async def motion_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await select_mode(update, context, "motion")


async def blur_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await select_mode(update, context, "blur")


async def bokep_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await select_mode(update, context, "bokep")


async def run_command(*args: str, timeout: int = 360) -> None:
    process = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        _, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        process.kill()
        await process.communicate()
        raise RuntimeError("Prosesnya kelamaan, bb. Coba file atau klip yang lebih pendek.")

    if process.returncode != 0:
        logger.error("Command failed: %s", stderr.decode("utf-8", errors="replace")[-2500:])
        raise RuntimeError(
            "Media-nya nggak bisa diproses. Cek format, durasi, atau akses link-nya, ya."
        )


def extract_x_post_id(url: str) -> str | None:
    match = re.search(r"(?:twitter\.com|x\.com|fixupx\.com|fxtwitter\.com)/[^/?#]+/status(?:es)?/(\d+)", url, re.I)
    if not match:
        match = re.search(r"(?:twitter\.com|x\.com)/i/web/status/(\d+)", url, re.I)
    return match.group(1) if match else None


def _walk_status_objects(value):
    """Yield nested post objects that may hold quoted/reposted media."""
    if not isinstance(value, dict):
        return
    yield value
    for key in ("quote", "retweeted_status", "repost", "quoted_status", "original"):
        child = value.get(key)
        if isinstance(child, dict) and child.get("type") != "tombstone":
            yield from _walk_status_objects(child)


def _fx_video_formats(payload: dict) -> list[dict]:
    status = payload.get("status") or {}
    found = []
    seen = set()
    for post in _walk_status_objects(status):
        media = post.get("media") or {}
        videos = list(media.get("videos") or [])
        for item in (media.get("all") or []):
            if isinstance(item, dict) and str(item.get("type", "")).lower() in {"video", "gif"}:
                videos.append(item)
        for video in videos:
            if not isinstance(video, dict):
                continue
            formats = video.get("formats") or []
            if isinstance(formats, list):
                for fmt in formats:
                    if not isinstance(fmt, dict):
                        continue
                    url = fmt.get("url")
                    container = str(fmt.get("container") or "").lower()
                    if url and (container == "mp4" or ".mp4" in str(url).lower()):
                        key = str(url)
                        if key not in seen:
                            seen.add(key)
                            found.append({**fmt, "url": key})
            direct = video.get("url")
            if direct and ".mp4" in str(direct).lower() and str(direct) not in seen:
                seen.add(str(direct))
                found.append({
                    "url": str(direct),
                    "height": video.get("height") or 0,
                    "bitrate": 0,
                    "container": "mp4",
                })
    return found


async def _download_stream(url: str, destination: Path) -> None:
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
        "Referer": "https://x.com/",
    }
    total = 0
    timeout = httpx.Timeout(60.0, connect=20.0)
    async with httpx.AsyncClient(follow_redirects=True, timeout=timeout, headers=headers) as client:
        async with client.stream("GET", url) as response:
            response.raise_for_status()
            content_length = int(response.headers.get("content-length", "0") or 0)
            if content_length and content_length > MAX_DOWNLOAD_BYTES:
                raise RuntimeError(f"File-nya lebih dari batas {MAX_DOWNLOAD_MB} MB.")
            with destination.open("wb") as output:
                async for chunk in response.aiter_bytes(1024 * 256):
                    total += len(chunk)
                    if total > MAX_DOWNLOAD_BYTES:
                        raise RuntimeError(f"File-nya melewati batas {MAX_DOWNLOAD_MB} MB.")
                    output.write(chunk)
    if total == 0:
        destination.unlink(missing_ok=True)
        raise RuntimeError("Server sumber mengirim file kosong.")


async def download_x_via_fx(url: str, folder: Path, quality: str) -> Path:
    post_id = extract_x_post_id(url)
    if not post_id:
        raise RuntimeError("ID post X tidak terbaca dari link.")
    api_url = f"https://api.fxtwitter.com/2/status/{post_id}"
    timeout = httpx.Timeout(30.0, connect=15.0)
    async with httpx.AsyncClient(follow_redirects=True, timeout=timeout, headers={
        "User-Agent": "AllMyMediasBot/5.4 (+https://x.com/)",
        "Accept": "application/json",
    }) as client:
        response = await client.get(api_url)
        response.raise_for_status()
        payload = response.json()

    if int(payload.get("code", response.status_code)) >= 400:
        raise RuntimeError(f"FxTwitter API returned code {payload.get('code')}.")
    formats = _fx_video_formats(payload)
    if not formats:
        raise RuntimeError("FxTwitter API tidak menemukan lampiran video MP4 pada post ini.")

    limit = {"360": 360, "480": 480, "720": 720}.get(quality)
    if limit:
        eligible = [f for f in formats if int(f.get("height") or 0) <= limit]
        chosen_pool = eligible or formats
    else:
        chosen_pool = formats
    chosen = max(
        chosen_pool,
        key=lambda f: (int(f.get("height") or 0), int(f.get("bitrate") or 0), int(f.get("size") or 0)),
    )
    destination = folder / "source.mp4"
    await _download_stream(chosen["url"], destination)
    logger.info(
        "X direct extractor succeeded: post_id=%s height=%s quality=%s bytes=%s",
        post_id, chosen.get("height"), quality, destination.stat().st_size,
    )
    return destination


async def download_x_via_gallery(url: str, folder: Path, quality: str) -> Path:
    """Fallback extractor configured to include reposted and quoted post media."""
    output_dir = folder / "gallery_fallback"
    output_dir.mkdir(parents=True, exist_ok=True)
    await run_command(
        "gallery-dl",
        "--directory", str(output_dir),
        "--filename", "{tweet_id}_{num}.{extension}",
        "-o", "extractor.twitter.retweets=true",
        "-o", "extractor.twitter.quoted=true",
        "-o", "extractor.twitter.videos=ytdl",
        "-o", "extractor.twitter.cards=ytdl",
        url,
        timeout=420,
    )
    videos = [p for p in output_dir.rglob("*") if p.is_file() and p.suffix.lower() in {".mp4", ".m4v", ".mov", ".mkv", ".webm"}]
    if not videos:
        raise RuntimeError("gallery-dl tidak menemukan file video.")
    source = max(videos, key=lambda p: p.stat().st_size)
    destination = folder / "source.mp4"
    if source.suffix.lower() == ".mp4":
        shutil.copy2(source, destination)
    else:
        await run_command(
            FFMPEG_BIN, "-y", "-i", str(source), "-c:v", "libx264", "-c:a", "aac",
            "-movflags", "+faststart", str(destination), timeout=420,
        )
    return destination


async def download_from_url(url: str, folder: Path, quality: str = "best") -> Path:
    if not is_http_url(url):
        raise RuntimeError("Link-nya kurang tepat. Pakai URL yang diawali http:// atau https://.")

    is_x = bool(extract_x_post_id(url)) or any(host in urlparse(url).netloc.lower() for host in ("x.com", "twitter.com"))
    errors = []

    if is_x:
        try:
            return await download_x_via_fx(url, folder, quality)
        except Exception as error:
            errors.append(f"FxTwitter: {error}")
            logger.warning("FxTwitter extractor failed: %s", error)

        try:
            return await download_x_via_gallery(url, folder, quality)
        except Exception as error:
            errors.append(f"gallery-dl: {error}")
            logger.warning("gallery-dl extractor failed: %s", error)

    output_template = str(folder / "ytdlp-source.%(ext)s")
    quality_limit = {"360": 360, "480": 480, "720": 720}.get(quality)
    format_selector = (
        f"bv*[height<={quality_limit}]+ba/b[height<={quality_limit}]/bv*+ba/b"
        if quality_limit else "bv*+ba/b"
    )
    try:
        await run_command(
            YTDLP_BIN,
            "--no-playlist",
            "--no-warnings",
            "--restrict-filenames",
            "--max-filesize", str(MAX_DOWNLOAD_BYTES),
            "--socket-timeout", "25",
            "--retries", "3",
            "--fragment-retries", "3",
            "--extractor-retries", "3",
            "--retry-sleep", "http:1:3",
            "--merge-output-format", "mp4",
            "-f", format_selector,
            "--ffmpeg-location", FFMPEG_BIN,
            "-o", output_template,
            url,
            timeout=480,
        )
    except Exception as error:
        errors.append(f"yt-dlp: {error}")
        if is_x:
            logger.error("All X extractors failed: %s", " | ".join(errors))
            raise RuntimeError(
                "X belum berhasil memberikan file video. Sudah dicoba lewat FxTwitter, gallery-dl, "
                "dan yt-dlp. Bisa jadi post tidak terbuka untuk extractor publik, X sedang membatasi "
                "permintaan server, atau post tersebut tidak menyediakan video yang dapat diunduh."
            ) from error
        raise

    candidates = [path for path in folder.glob("ytdlp-source.*") if path.is_file()]
    if not candidates:
        raise RuntimeError("Aku nggak nemu video yang bisa diambil dari link itu.")

    source = max(candidates, key=lambda path: path.stat().st_size)
    if source.stat().st_size > MAX_DOWNLOAD_BYTES:
        raise RuntimeError(f"File-nya lebih dari batas {MAX_DOWNLOAD_MB} MB.")

    if source.suffix.lower() != ".mp4":
        mp4_path = folder / "source-converted.mp4"
        await run_command(
            FFMPEG_BIN, "-y", "-i", str(source),
            "-c:v", "libx264", "-c:a", "aac",
            "-movflags", "+faststart", str(mp4_path), timeout=420,
        )
        source = mp4_path

    return source


async def download_telegram_file(message, folder: Path) -> Path:
    file_id = None
    suffix = ".bin"

    if message.video:
        file_id, suffix = message.video.file_id, ".mp4"
    elif message.animation:
        file_id, suffix = message.animation.file_id, ".mp4"
    elif message.audio:
        file_id, suffix = message.audio.file_id, ".audio"
    elif message.voice:
        file_id, suffix = message.voice.file_id, ".ogg"
    elif message.video_note:
        file_id, suffix = message.video_note.file_id, ".mp4"
    elif message.document:
        document = message.document
        mime = (document.mime_type or "").lower()
        if not (mime.startswith("video/") or mime.startswith("audio/")):
            raise RuntimeError("Kirim dokumen audio atau video, ya bb.")
        file_id = document.file_id
        suffix = Path(document.file_name or "media.bin").suffix or ".bin"

    if not file_id:
        raise RuntimeError("Kirim file video atau audio yang didukung.")

    telegram_file = await message.get_bot().get_file(file_id)
    destination = folder / f"input{suffix}"
    await telegram_file.download_to_drive(custom_path=destination)

    if destination.stat().st_size > MAX_DOWNLOAD_BYTES:
        raise RuntimeError(f"File-nya lebih dari batas {MAX_DOWNLOAD_MB} MB.")
    return destination


async def convert_to_voice(source: Path, output: Path) -> None:
    await run_command(
        FFMPEG_BIN, "-y", "-i", str(source),
        "-vn", "-ac", "1", "-ar", "48000",
        "-c:a", "libopus", "-b:a", "64k",
        "-application", "voip", "-f", "ogg", str(output),
    )


async def convert_to_video_note(
    source: Path,
    output: Path,
    with_sound: bool,
) -> None:
    audio_args = (
        ["-c:a", "aac", "-b:a", "96k", "-ac", "2", "-shortest"]
        if with_sound
        else ["-an"]
    )
    await run_command(
        FFMPEG_BIN, "-y", "-i", str(source),
        "-t", str(MAX_VIDEO_NOTE_SECONDS),
        "-vf",
        "crop='min(iw,ih)':'min(iw,ih)',scale=384:384:force_original_aspect_ratio=decrease,fps=30,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "27", "-movflags", "+faststart",
        "-pix_fmt", "yuv420p",
        *audio_args,
        str(output),
    )


async def convert_to_gif(source: Path, output: Path, folder: Path) -> None:
    palette = folder / "palette.png"
    await run_command(
        FFMPEG_BIN, "-y", "-t", str(MAX_GIF_SECONDS), "-i", str(source),
        "-vf", "fps=10,scale=480:-1:flags=lanczos,palettegen",
        str(palette),
    )
    await run_command(
        FFMPEG_BIN, "-y", "-t", str(MAX_GIF_SECONDS), "-i", str(source),
        "-i", str(palette),
        "-filter_complex",
        "[0:v]fps=10,scale=480:-1:flags=lanczos[v];[v][1:v]paletteuse",
        "-loop", "0", str(output),
    )


async def probe_duration(source: Path) -> float:
    process = await asyncio.create_subprocess_exec(
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(source),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    if process.returncode != 0:
        logger.warning("ffprobe failed: %s", stderr.decode("utf-8", errors="replace")[-1000:])
        raise RuntimeError("Durasi video-nya nggak bisa dibaca.")
    try:
        return float(stdout.decode().strip())
    except (TypeError, ValueError):
        raise RuntimeError("Durasi video-nya nggak bisa dibaca.")


async def crop_mp4(source: Path, output: Path, start: float, end: float) -> None:
    if start < 0 or end <= start:
        raise RuntimeError("Rentang waktunya nggak valid. Waktu akhir harus setelah waktu mulai.")
    media_duration = await probe_duration(source)
    if start >= media_duration:
        raise RuntimeError(f"Waktu mulai melewati durasi video ({media_duration:.1f} detik).")
    if end > media_duration + 0.5:
        raise RuntimeError(f"Waktu akhir melewati durasi video ({media_duration:.1f} detik).")
    duration = end - start
    await run_command(
        FFMPEG_BIN, "-y", "-ss", f"{start:.3f}", "-i", str(source),
        "-t", f"{duration:.3f}", "-map", "0:v:0", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        "-avoid_negative_ts", "make_zero", str(output), timeout=420,
    )
    if not output.exists() or output.stat().st_size == 0:
        raise RuntimeError("Bagian video itu tidak ditemukan. Cek lagi rentang waktunya.")
    if output.stat().st_size > MAX_DOWNLOAD_BYTES:
        raise RuntimeError(f"Hasil crop lebih dari batas {MAX_DOWNLOAD_MB} MB.")


async def send_success_message(message) -> None:
    await message.reply_text("Enjoy your sex, hihi :3")


async def send_converted(
    update: Update,
    mode: str,
    source: Path,
    folder: Path,
    with_sound: bool = True,
    crop_range: tuple[float, float] | None = None,
) -> None:
    message = update.effective_message

    if mode == "desah":
        output = folder / "voice.ogg"
        await convert_to_voice(source, output)
        with output.open("rb") as media:
            await message.reply_voice(voice=media)
        await send_success_message(message)

    elif mode == "livesex":
        output = folder / "video_note.mp4"
        await convert_to_video_note(source, output, with_sound)
        with output.open("rb") as media:
            await message.reply_video_note(video_note=media, length=384)
        await send_success_message(message)

    elif mode == "motion":
        output = folder / "motion.gif"
        await convert_to_gif(source, output, folder)
        with output.open("rb") as media:
            await message.reply_animation(animation=media)
        await send_success_message(message)

    elif mode == "bokep":
        if crop_range is not None:
            cropped = folder / "cropped.mp4"
            await crop_mp4(source, cropped, crop_range[0], crop_range[1])
            source = cropped
        if source.suffix.lower() != ".mp4":
            raise RuntimeError("Hasil unduhannya belum berupa MP4.")
        with source.open("rb") as media:
            await message.reply_video(
                video=media,
                supports_streaming=True,
                caption="Here you go, bb. :p",
            )
        await send_success_message(message)


async def blur_media(message) -> None:
    caption = message.caption
    if message.photo:
        await message.reply_photo(
            photo=message.photo[-1].file_id,
            has_spoiler=True,
            caption=caption,
        )
    elif message.video:
        await message.reply_video(
            video=message.video.file_id,
            has_spoiler=True,
            caption=caption,
        )
    elif message.animation:
        await message.reply_animation(
            animation=message.animation.file_id,
            has_spoiler=True,
            caption=caption,
        )
    else:
        raise RuntimeError("Blur menerima foto, video, atau GIF yang dikirim langsung ke bot.")

    await send_success_message(message)


async def process_conversion(
    update: Update,
    mode: str,
    source_getter,
    with_sound: bool = True,
    crop_range: tuple[float, float] | None = None,
) -> None:
    message = update.effective_message
    status = {
        "desah": "Give me a moment, bb. I'm making your Voice Note...",
        "livesex": "Hold on, cayang. I'm preparing your Video Note...",
        "motion": "A little patience, darling. Your GIF is on its way...",
        "bokep": "On it, bb. I'm fetching your MP4...",
    }.get(mode, "Working on your media, darling...")
    await message.reply_text(status)

    try:
        with tempfile.TemporaryDirectory(prefix="allmymedias_") as temporary:
            folder = Path(temporary)
            source = await source_getter(folder)
            await send_converted(update, mode, source, folder, with_sound, crop_range)
    except Exception as error:
        logger.exception("Media processing failed")
        await message.reply_text(f"Oops, that didn't work, bb. {error}")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return

    mode = context.user_data.get("mode")
    text = (message.text or message.caption or "").strip()

    if context.user_data.get("bokep_waiting_range"):
        try:
            if "-" not in text:
                raise ValueError("Pakai format START-END, misalnya 00:30-01:45 atau 45-105 (detik).")
            start_text, end_text = text.split("-", 1)
            start_time = parse_timestamp(start_text)
            end_time = parse_timestamp(end_text)
            if end_time <= start_time:
                raise ValueError("Waktu akhir harus lebih besar daripada waktu mulai.")
            url = context.user_data.pop("bokep_url", None)
            context.user_data.pop("bokep_waiting_range", None)
            if not url:
                raise ValueError("Link-nya hilang. Mulai lagi lewat /bokep, ya bb.")
            quality = context.user_data.pop("bokep_quality", "best")
            async def crop_url_getter(folder: Path) -> Path:
                return await download_from_url(url, folder, quality)
            await process_conversion(update, "bokep", crop_url_getter, crop_range=(start_time, end_time))
        except ValueError as error:
            await message.reply_text(
                f"Format waktunya belum pas, bb. {error}\n\n"
                "Contoh: 00:30-01:45 (menit:detik) atau 45-105 (detik). Coba lagi, ya."
            )
        return

    if text and is_http_url(text):
        if not mode:
            await message.reply_text("Pilih dulu servicenya, bb. Ketik /start, ya. :p")
            return
        if mode == "blur":
            await message.reply_text(
                "For Blur, send or forward the media directly to me, darling. "
                "External links aren't supported here."
            )
            return

        if mode == "bokep":
            context.user_data["bokep_url"] = text
            await message.reply_text(
                "Pick your MP4 resolution first, bb. ❤️",
                reply_markup=bokep_quality_keyboard(),
            )
            return

        async def url_getter(folder: Path) -> Path:
            return await download_from_url(text, folder)

        await process_conversion(
            update,
            mode,
            url_getter,
            context.user_data.get("livesex_audio", True),
        )
        return

    if mode == "blur":
        try:
            await blur_media(message)
        except Exception as error:
            await message.reply_text(str(error))
        return

    if mode in {"desah", "livesex", "motion"}:
        if not (
            message.video or message.animation or message.audio or
            message.voice or message.video_note or message.document
        ):
            await message.reply_text("Kirim file video/audio atau link publik yang didukung, bb.")
            return

        async def telegram_getter(folder: Path) -> Path:
            return await download_telegram_file(message, folder)

        await process_conversion(
            update,
            mode,
            telegram_getter,
            context.user_data.get("livesex_audio", True),
        )
        return

    if mode == "bokep":
        await message.reply_text("Drop the public video link here, bb. X links are especially welcome. :p")
        return

    if message.photo or message.video or message.animation:
        try:
            await blur_media(message)
        except Exception as error:
            await message.reply_text(str(error))
    elif text:
        await message.reply_text("Pilih service lewat /start atau pakai /desah, /livesex, /motion, /blur, atau /bokep.")


async def process_conversion_from_message(message, context, mode: str, source_getter) -> None:
    status = "On it, bb. I'm fetching your MP4..."
    await message.reply_text(status)
    try:
        with tempfile.TemporaryDirectory(prefix="allmymedias_") as temporary:
            folder = Path(temporary)
            source = await source_getter(folder)
            if source.suffix.lower() != ".mp4":
                raise RuntimeError("Hasil unduhannya belum berupa MP4.")
            with source.open("rb") as media:
                await message.reply_video(video=media, supports_streaming=True, caption="Here you go, bb. :p")
            await message.reply_text("Enjoy your sex, hihi :3")
    except Exception as error:
        logger.exception("MP4 processing failed")
        await message.reply_text(f"Oops, that didn't work, bb. {error}")


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    action = query.data

    if action == "mode:help":
        await query.message.reply_text(HELP_TEXT, parse_mode="Markdown")
        return

    if action.startswith("bokepq:"):
        quality = action.split(":", 1)[1]
        if not context.user_data.get("bokep_url"):
            await query.message.reply_text("Link-nya sudah nggak tersimpan, bb. Kirim lagi lewat /bokep, ya.")
            return
        context.user_data["bokep_quality"] = quality
        label = {"360": "360p", "480": "480p", "720": "720p", "best": "Best Available"}.get(quality, "Best Available")
        await query.message.reply_text(
            f"Lovely. Resolution: {label}. Now choose full video or crop a clip.",
            reply_markup=bokep_keyboard(),
        )
        return

    if action == "bokep:full":
        url = context.user_data.pop("bokep_url", None)
        if not url:
            await query.message.reply_text("Link-nya sudah nggak tersimpan, bb. Kirim lagi lewat /bokep, ya.")
            return
        quality = context.user_data.pop("bokep_quality", "best")
        async def full_url_getter(folder: Path) -> Path:
            return await download_from_url(url, folder, quality)
        await process_conversion_from_message(query.message, context, "bokep", full_url_getter)
        return

    if action == "bokep:crop":
        if not context.user_data.get("bokep_url"):
            await query.message.reply_text("Kirim link-nya lagi lewat /bokep, bb.")
            return
        context.user_data["bokep_waiting_range"] = True
        await query.message.reply_text(
            "Send the clip range in this format: START-END\n\n"
            "Examples:\n"
            "• 00:30-01:45 (from 30 seconds to 1 minute 45 seconds)\n"
            "• 01:02:10-01:03:20 (hours:minutes:seconds)\n"
            "• 45-105 (seconds)\n\n"
            "The end time must be later than the start time, bb. ❤️"
        )
        return

    if action.startswith("livesex:"):
        choice = action.split(":", 1)[1]
        context.user_data["mode"] = "livesex"
        context.user_data["livesex_audio"] = (choice == "sound")
        label = "with the original sound 🔊" if choice == "sound" else "without sound 🤫"
        await query.message.reply_text(
            f"Lovely choice, darling. Video Note {label} it is.\n\n"
            "Now send or forward your video, or drop a public link. :p"
        )
        return

    if action.startswith("mode:"):
        mode = action.split(":", 1)[1]
        await select_mode_from_callback(query, context, mode)


async def select_mode_from_callback(query, context, mode: str) -> None:
    context.user_data["mode"] = mode
    context.user_data.pop("livesex_audio", None)
    context.user_data.pop("bokep_url", None)
    context.user_data.pop("bokep_waiting_range", None)
    context.user_data.pop("bokep_quality", None)

    prompts = {
        "desah": (
            "Ooh, wanna hear something? :p\n\n"
            "Send or forward your video, audio, or a public link. "
            "I'll turn the audio into a Voice Note for you."
        ),
        "livesex": (
            "Feeling a bit too expressive? :p\n\n"
            "Send or forward your video, or drop a public link. "
            "I'll turn it into a lovely little circular Video Note.\n\n"
            "Video Notes can be up to 60 seconds. If it fails, make sure your video is no longer than 60 seconds.\n\n"
            "How would you like it, darling?"
        ),
        "motion": (
            "Let's make it move, shall we? :p\n\n"
            "Send or forward a video, or drop a public link. "
            "I'll turn your favorite porns into a GIF."
        ),
        "blur": (
            "Oh, someone's got something to hide? 👀\n\n"
            "Send or forward your photo, video, or GIF. "
            "I'll put a bit of spoiler over it."
        ),
        "bokep": (
            "OHH, now we're talking. :p\n\n"
            "Kirim atau forward link bokepnya dulu, bb. Kalau dari X, lebih bagus lagi!\n\n"
            "Make sure the account is public, yaa. No private accounts, no login-required "
            "links, and no inaccessible posts. Setelah link dikirim, kamu bisa pilih resolusi, "
            "download full video, atau crop bagian tertentu menjadi MP4."
        ),
    }

    markup = livesex_keyboard() if mode == "livesex" else None
    await query.message.reply_text(prompts[mode], reply_markup=markup)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN belum diatur di Railway Variables dengan nama BOT_TOKEN.")

    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("menu", show_menu))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("about", about_command))
    application.add_handler(CommandHandler("desah", desah_command))
    application.add_handler(CommandHandler("livesex", livesex_command))
    application.add_handler(CommandHandler("motion", motion_command))
    application.add_handler(CommandHandler("blur", blur_command))
    application.add_handler(CommandHandler("bokep", bokep_command))
    application.add_handler(CallbackQueryHandler(button_handler, pattern=r"^(mode:|livesex:|bokep:|bokepq:)"))
    application.add_handler(
        MessageHandler(
            (
                filters.PHOTO | filters.VIDEO | filters.ANIMATION |
                filters.AUDIO | filters.VOICE | filters.VIDEO_NOTE |
                filters.Document.ALL | filters.TEXT
            ) & ~filters.COMMAND,
            handle_message,
        )
    )

    logger.info("All My Medias Bot build=%s is starting.", BUILD_VERSION)
    application.run_polling()


if __name__ == "__main__":
    main()
