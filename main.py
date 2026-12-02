import json
import logging

from pathlib import Path

from telegram import BotCommand

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

from core.session_manager import SessionManager

from handlers.start import (
    start,
    new_agent,
    agent_status,
    stop_agent,
)

from handlers.chat import chat_message

from handlers.permissions import permission_callback

from handlers.skills import (
    skill_command,
    skill_callback,
)

from handlers.github import (
    github_command,
    github_callback,
    github_message,
)


BASE_DIR = Path(__file__).resolve().parent


def load_config():
    config_path = BASE_DIR / "config.json"

    with config_path.open("r", encoding="utf-8") as file:
        return json.load(file)


async def post_init(application):
    manager = SessionManager(application.bot)

    application.bot_data["session_manager"] = manager

    await manager.restore_agents()

    commands = [
        BotCommand("start", "Dashboard utama"),
        BotCommand("new", "Buat agent baru"),
        BotCommand("github", "GitHub integration"),
        BotCommand("skill", "Pilih skill AI"),
        BotCommand("status", "Status agent"),
        BotCommand("stop", "Hentikan agent"),
        BotCommand("help", "Bantuan"),
    ]

    await application.bot.set_my_commands(commands)

    print("[OK] Session Manager initialized")
    print("[OK] Headless Agent Core ready")
    print("[OK] Skill Manager initialized")
    print("[OK] GitHub Manager initialized")
    print("[OK] Telegram commands registered")
    print("[OK] SANN404 AGENT started")


async def post_shutdown(application):
    manager = application.bot_data.get("session_manager")

    if manager:
        await manager.shutdown()

    print("[OK] All Headless agents stopped")


async def help_command(update, context):
    config = context.application.bot_data["config"]

    user = update.effective_user

    if not user or user.id not in config["authorized_users"]:
        return

    await update.effective_message.reply_text(
        "SANN404 AGENT COMMANDS\n\n"
        "/start - Dashboard\n"
        "/new - Buat agent\n"
        "/github - GitHub integration\n"
        "/skill - Pilih skill AI\n"
        "/status - Status agent\n"
        "/stop - Hentikan agent\n"
        "/help - Bantuan\n\n"
        "Kirim pesan biasa untuk berkomunikasi dengan AI Agent."
    )


def main():
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )

    logging.getLogger("httpx").setLevel(logging.WARNING)

    config = load_config()

    token = config.get("bot_token")

    if not token or token == "MASUKKAN_TOKEN_BOT_TELEGRAM_DI_SINI":
        raise RuntimeError(
            "Telegram bot token belum dikonfigurasi"
        )

    application = (
        Application.builder()
        .token(token)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    application.bot_data["config"] = config

    application.add_handler(
        CommandHandler("start", start)
    )

    application.add_handler(
        CommandHandler("new", new_agent)
    )

    application.add_handler(
        CommandHandler("github", github_command)
    )

    application.add_handler(
        CommandHandler("skill", skill_command)
    )

    application.add_handler(
        CommandHandler("status", agent_status)
    )

    application.add_handler(
        CommandHandler("stop", stop_agent)
    )

    application.add_handler(
        CommandHandler("help", help_command)
    )

    application.add_handler(
        CallbackQueryHandler(
            permission_callback,
            pattern=r"^perm\|"
        )
    )

    application.add_handler(
        CallbackQueryHandler(
            skill_callback,
            pattern=r"^sk:"
        )
    )

    application.add_handler(
        CallbackQueryHandler(
            github_callback,
            pattern=r"^gh:"
        )
    )

    application.add_handler(
        CallbackQueryHandler(
            new_agent,
            pattern="^new_agent$"
        )
    )

    application.add_handler(
        CallbackQueryHandler(
            agent_status,
            pattern="^agent_status$"
        )
    )

    application.add_handler(
        CallbackQueryHandler(
            stop_agent,
            pattern="^stop_agent$"
        )
    )

    # GitHub input handler harus berada di group terpisah.
    # Agar pesan biasa tetap diteruskan ke chat_message.
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            github_message
        ),
        group=-1
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            chat_message
        )
    )

    print("Starting SANN404 AGENT...")

    application.run_polling()


if __name__ == "__main__":
    main()
