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
MAX_MEDIA_SECONDS = int(os.environ.get("MAX_MEDIA_SECONDS", "60"))
MAX_GIF_SECONDS = int(os.environ.get("MAX_GIF_SECONDS", "15"))

FFMPEG_BIN = shutil.which("ffmpeg") or "ffmpeg"
YTDLP_BIN = shutil.which("yt-dlp") or "yt-dlp"

INTRODUCTION = (
    "Sex with spice!\n\n"
    "Your NSFW-friendly media censor and converter. Blur your photos, videos, "
    "and GIFs before sending them into the wild. You can also convert your "
    "videos (mp4) from X or any sources to GIFs, Voice Notes, and Video Notes. "
    "Made for your spicy exchanges!\n\n"
    "Lovingly developed and builth by @chavngmin.\n"
    "GitHub: prairiee-dev (<3)\n\n"
    "Selamat etot ❤️"
)

MENU_TEXT = "Choose your service, darling :p\n\nChoose a button, then send a media file or a supported public URL."


def menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Desah 🎙", callback_data="mode:desah"),
            InlineKeyboardButton("Live Sex 🔴", callback_data="mode:livesex"),
        ],
        [
            InlineKeyboardButton("Motion 🎞", callback_data="mode:motion"),
            InlineKeyboardButton("Blur 🙈", callback_data="mode:blur"),
        ],
        [InlineKeyboardButton("Help / Panduan", callback_data="mode:help")],
    ])


def is_http_url(value: str) -> bool:
    try:
        parsed = urlparse(value.strip())
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
    except Exception:
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("mode", None)
    await update.effective_message.reply_text(
        INTRODUCTION + "\n\n" + MENU_TEXT,
        reply_markup=menu_keyboard(),
        disable_web_page_preview=True,
    )


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("mode", None)
    await update.effective_message.reply_text(MENU_TEXT, reply_markup=menu_keyboard())


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "Panduan All My Medias :p\n\n"
        "/desah — ubah video/audio menjadi Voice Note.\n"
        "/livesex — ubah video menjadi Video Note bulat.\n"
        "/motion — ubah video menjadi GIF.\n"
        "/blur — beri spoiler pada foto/video/GIF.\n"
        "/start atau /menu — tampilkan menu.\n"
        "/about — informasi developer.\n\n"
        "Pilih layanan, lalu kirim/forward media atau URL publik yang didukung. "
        "Konversi URL berjalan di server dan bergantung pada dukungan situs sumber."
    )


async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "All My Medias Bot\n"
        "Lovingly developed and builth by @chavngmin.\n"
        "GitHub: prairiee-dev (<3)"
    )


async def select_mode(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    mode: str,
) -> None:
    context.user_data["mode"] = mode
    prompts = {
        "desah": "Kirim file audio/video atau URL publik. Aku akan membuat Voice Note.",
        "livesex": "Kirim video atau URL publik. Aku akan membuat Video Note bulat.",
        "motion": "Kirim video atau URL publik. Aku akan mengubahnya menjadi GIF.",
        "blur": "Kirim atau forward foto, video, atau GIF. Aku akan menambahkan spoiler.",
    }
    await update.effective_message.reply_text(prompts[mode])


async def desah_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await select_mode(update, context, "desah")


async def livesex_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await select_mode(update, context, "livesex")


async def motion_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await select_mode(update, context, "motion")


async def blur_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await select_mode(update, context, "blur")


async def run_command(*args: str, timeout: int = 300) -> None:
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
        raise RuntimeError("Proses terlalu lama dan dihentikan. Coba file yang lebih pendek.")

    if process.returncode != 0:
        logger.error("Command failed: %s", stderr.decode("utf-8", errors="replace")[-2000:])
        raise RuntimeError("Media tidak dapat diproses. Periksa format, durasi, atau sumbernya.")


async def download_from_url(url: str, folder: Path) -> Path:
    if not is_http_url(url):
        raise RuntimeError("URL tidak valid. Gunakan tautan http:// atau https://.")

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
        timeout=360,
    )

    candidates = [path for path in folder.glob("source.*") if path.is_file()]
    if not candidates:
        raise RuntimeError("Tidak ada media yang berhasil diambil dari URL tersebut.")

    source = max(candidates, key=lambda path: path.stat().st_size)
    if source.stat().st_size > MAX_DOWNLOAD_BYTES:
        raise RuntimeError(f"File melebihi batas {MAX_DOWNLOAD_MB} MB.")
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
            raise RuntimeError("Untuk konversi, dokumen harus berupa file audio atau video.")
        file_id = document.file_id
        suffix = Path(document.file_name or "media.bin").suffix or ".bin"

    if not file_id:
        raise RuntimeError("Kirim file video atau audio yang didukung.")

    telegram_file = await message.get_bot().get_file(file_id)
    destination = folder / f"input{suffix}"
    await telegram_file.download_to_drive(destination=destination)

    if destination.stat().st_size > MAX_DOWNLOAD_BYTES:
        raise RuntimeError(f"File melebihi batas {MAX_DOWNLOAD_MB} MB.")
    return destination


async def convert_to_voice(source: Path, output: Path) -> None:
    await run_command(
        FFMPEG_BIN, "-y", "-i", str(source),
        "-vn", "-ac", "1", "-ar", "48000",
        "-c:a", "libopus", "-b:a", "64k",
        "-application", "voip", "-f", "ogg", str(output),
    )


async def convert_to_video_note(source: Path, output: Path) -> None:
    await run_command(
        FFMPEG_BIN, "-y", "-i", str(source),
        "-t", str(MAX_MEDIA_SECONDS),
        "-vf",
        "crop='min(iw,ih)':'min(iw,ih)',scale=384:384:force_original_aspect_ratio=decrease,fps=30,format=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "27", "-movflags", "+faststart",
        "-pix_fmt", "yuv420p", str(output),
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


async def send_converted(update: Update, mode: str, source: Path, folder: Path) -> None:
    message = update.effective_message

    if mode == "desah":
        output = folder / "voice.ogg"
        await convert_to_voice(source, output)
        with output.open("rb") as media:
            await message.reply_voice(voice=media, caption="Desah selesai :p")

    elif mode == "livesex":
        output = folder / "video_note.mp4"
        await convert_to_video_note(source, output)
        with output.open("rb") as media:
            await message.reply_video_note(video_note=media, length=384)

    elif mode == "motion":
        output = folder / "motion.gif"
        await convert_to_gif(source, output, folder)
        with output.open("rb") as media:
            await message.reply_animation(animation=media, caption="Motion complete :p")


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
        raise RuntimeError("Blur menerima foto, video, atau GIF yang dikirim sebagai media Telegram.")


async def process_conversion(update: Update, mode: str, source_getter) -> None:
    message = update.effective_message
    await message.reply_text("Media received. Give me a moment, darling :p")

    try:
        with tempfile.TemporaryDirectory(prefix="allmymedias_") as temporary:
            folder = Path(temporary)
            source = await source_getter(folder)
            await send_converted(update, mode, source, folder)
    except Exception as error:
        logger.exception("Conversion failed")
        await message.reply_text(f"Gagal memproses media: {error}")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return

    mode = context.user_data.get("mode")
    text = (message.text or message.caption or "").strip()

    if text and is_http_url(text):
        if not mode:
            await message.reply_text("Pilih layanan dulu melalui /start atau /desah, /livesex, /motion.")
            return
        if mode == "blur":
            await message.reply_text("Untuk Blur, kirim atau forward media langsung ke bot. URL belum didukung.")
            return

        async def url_getter(folder: Path) -> Path:
            return await download_from_url(text, folder)

        await process_conversion(update, mode, url_getter)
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
            await message.reply_text("Kirim file video/audio atau URL publik yang didukung.")
            return

        async def telegram_getter(folder: Path) -> Path:
            return await download_telegram_file(message, folder)

        await process_conversion(update, mode, telegram_getter)
        return

    # Convenient default for media: apply spoiler when no mode is selected.
    if message.photo or message.video or message.animation:
        try:
            await blur_media(message)
        except Exception as error:
            await message.reply_text(str(error))
    elif text:
        await message.reply_text("Pilih layanan lewat /start atau gunakan /desah, /livesex, /motion, /blur.")


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    mode = query.data.partition(":")[2]

    if mode == "help":
        await query.message.reply_text(
            "Pilih layanan, lalu kirim media atau URL publik:\n"
            "/desah · /livesex · /motion · /blur"
        )
        return

    context.user_data["mode"] = mode
    prompts = {
        "desah": "Kirim file audio/video atau URL publik untuk dibuat menjadi Voice Note.",
        "livesex": "Kirim video atau URL publik untuk dibuat menjadi Video Note bulat.",
        "motion": "Kirim video atau URL publik untuk diubah menjadi GIF.",
        "blur": "Kirim atau forward foto, video, atau GIF untuk diberi spoiler.",
    }
    await query.message.reply_text(prompts.get(mode, MENU_TEXT))


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN belum diatur di Railway Variables dengan nama BOT_TOKEN.")

    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("menu", menu))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("about", about_command))
    application.add_handler(CommandHandler("desah", desah_command))
    application.add_handler(CommandHandler("livesex", livesex_command))
    application.add_handler(CommandHandler("motion", motion_command))
    application.add_handler(CommandHandler("blur", blur_command))
    application.add_handler(CallbackQueryHandler(button_handler, pattern=r"^mode:"))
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
