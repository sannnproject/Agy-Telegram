from telegram import Update
from telegram.ext import ContextTypes

from keyboards.main_menu import main_menu


def authorized(update, context):
    config = context.application.bot_data["config"]
    user = update.effective_user

    return (
        user is not None
        and user.id in config["authorized_users"]
    )


async def send_reply(update, text, **kwargs):
    if update.callback_query:
        await update.callback_query.message.reply_text(
            text,
            **kwargs
        )
    else:
        await update.effective_message.reply_text(
            text,
            **kwargs
        )


async def check_access(update):
    if not update.callback_query:
        return authorized(update, None)

    return True


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not authorized(update, context):
        return

    text = (
        "SANN404 AGENT\n"
        "AI DEVELOPMENT CONTROL CENTER\n\n"
        "Powered by Antigravity Headless\n\n"
        "Status: Ready\n"
        "Organization: SANN404 FORUM GROUP\n\n"
        "Pilih tindakan untuk memulai."
    )

    await update.effective_message.reply_text(
        text,
        reply_markup=main_menu()
    )


async def new_agent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not authorized(update, context):
        if update.callback_query:
            await update.callback_query.answer(
                "Access denied",
                show_alert=True
            )
        return

    if update.callback_query:
        await update.callback_query.answer(
            "Creating agent..."
        )

    manager = context.application.bot_data["session_manager"]
    user_id = str(update.effective_user.id)

    try:
        agent = await manager.create_agent(user_id)

        session_id = agent.get("session_id") or (
            "Belum dibuat (dibuat saat instruksi pertama)"
        )
        model = agent.get("current_model") or "Default Antigravity"

        await send_reply(
            update,
            "AGENT CREATED SUCCESSFULLY\n\n"
            f"Engine: Antigravity Headless\n"
            f"Session: {session_id}\n"
            f"Model: {model}\n"
            f"Workspace: {agent['workspace']}\n\n"
            "Agent siap menerima instruksi."
        )

    except Exception as error:
        await send_reply(
            update,
            f"Gagal membuat agent:\n{error}"
        )


async def agent_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not authorized(update, context):
        if update.callback_query:
            await update.callback_query.answer(
                "Access denied",
                show_alert=True
            )
        return

    if update.callback_query:
        await update.callback_query.answer()

    manager = context.application.bot_data["session_manager"]
    user_id = str(update.effective_user.id)

    client = manager.get_agent(user_id)
    info = manager.get_agent_info(user_id)

    if not client or not info:
        await send_reply(
            update,
            "Belum ada agent aktif.\n"
            "Gunakan /new untuk membuat agent."
        )
        return

    session_id = info.get("session_id") or (
        "Menunggu instruksi pertama"
    )
    model = info.get("current_model") or "Default Antigravity"

    await send_reply(
        update,
        "AGENT STATUS\n\n"
        "Status: Active\n"
        "Engine: Antigravity Headless\n"
        f"Session: {session_id}\n"
        f"Model: {model}\n"
        f"Workspace: {info['workspace']}"
    )


async def stop_agent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not authorized(update, context):
        if update.callback_query:
            await update.callback_query.answer(
                "Access denied",
                show_alert=True
            )
        return

    if update.callback_query:
        await update.callback_query.answer()

    manager = context.application.bot_data["session_manager"]
    user_id = str(update.effective_user.id)

    stopped = await manager.close_agent(user_id)

    if stopped:
        text = "Agent berhasil dihentikan."
    else:
        text = "Tidak ada agent aktif."

    await send_reply(update, text)
