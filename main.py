import asyncio
import logging
import os
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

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
• Output is limited to 60 seconds by default.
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

I'll fetch the video and send it back as an MP4.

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
            "links, and no inaccessible posts. Kalau link-nya bisa dibaca, cusss langsung "
            "aku ambilin videonya dalam format MP4 buat kamu."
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


async def download_from_url(url: str, folder: Path) -> Path:
    if not is_http_url(url):
        raise RuntimeError("Link-nya kurang tepat. Pakai URL yang diawali http:// atau https://.")

    output_template = str(folder / "source.%(ext)s")
    await run_command(
        YTDLP_BIN,
        "--no-playlist",
        "--no-warnings",
        "--restrict-filenames",
        "--max-filesize", str(MAX_DOWNLOAD_BYTES),
        "--socket-timeout", "20",
        "--retries", "2",
        "--merge-output-format", "mp4",
        "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/best",
        "--ffmpeg-location", FFMPEG_BIN,
        "-o", output_template,
        url,
        timeout=420,
    )

    candidates = [path for path in folder.glob("source.*") if path.is_file()]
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
            "-movflags", "+faststart", str(mp4_path),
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
    await telegram_file.download_to_drive(destination=destination)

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


async def send_success_message(message) -> None:
    await message.reply_text("Enjoy your sex, hihi :3")


async def send_converted(
    update: Update,
    mode: str,
    source: Path,
    folder: Path,
    with_sound: bool = True,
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
            await send_converted(update, mode, source, folder, with_sound)
    except Exception as error:
        logger.exception("Media processing failed")
        await message.reply_text(f"Oops, that didn't work, bb. {error}")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return

    mode = context.user_data.get("mode")
    text = (message.text or message.caption or "").strip()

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


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    action = query.data

    if action == "mode:help":
        await query.message.reply_text(HELP_TEXT, parse_mode="Markdown")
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
            "links, and no inaccessible posts. Kalau link-nya bisa dibaca, cusss langsung "
            "aku ambilin videonya dalam format MP4 buat kamu."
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
    application.add_handler(CallbackQueryHandler(button_handler, pattern=r"^(mode:|livesex:)"))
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

    logger.info("All My Medias Bot is starting.")
    application.run_polling()


if __name__ == "__main__":
    main()
