import logging
import os

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError(
        "BOT_TOKEN belum diatur. Tambahkan token BotFather "
        "di Railway > Variables dengan nama BOT_TOKEN."
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "Halo! Kirim atau forward foto, video, atau GIF ke chat ini. "
        "Aku akan mengirim ulang medianya dengan efek spoiler.\n\n"
        "Media diproses langsung menggunakan Telegram file_id, "
        "jadi bot tidak perlu mengunduhnya ke perangkat."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "Cara menggunakan:\n"
        "1. Buka chat pribadi dengan bot.\n"
        "2. Kirim atau forward foto, video, atau GIF.\n"
        "3. Bot akan membalas dengan media yang sudah diberi spoiler.\n\n"
        "Perintah: /start dan /help"
    )


async def handle_media(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None:
        return

    # Reuse Telegram's file_id: no manual download or re-upload is needed.
    try:
        if message.photo:
            await message.reply_photo(
                photo=message.photo[-1].file_id,
                has_spoiler=True,
                caption=message.caption,
            )
        elif message.video:
            await message.reply_video(
                video=message.video.file_id,
                has_spoiler=True,
                caption=message.caption,
            )
        elif message.animation:
            await message.reply_animation(
                animation=message.animation.file_id,
                has_spoiler=True,
                caption=message.caption,
            )
    except Exception:
        logger.exception("Gagal mengirim ulang media dengan spoiler.")
        await message.reply_text(
            "Maaf, media gagal diproses. Coba kirim atau forward ulang."
        )


def main() -> None:
    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(
        MessageHandler(
            filters.PHOTO | filters.VIDEO | filters.ANIMATION,
            handle_media,
        )
    )

    application.run_polling()


if __name__ == "__main__":
    main()
