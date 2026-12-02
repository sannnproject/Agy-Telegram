from telegram import Update
from telegram.ext import ContextTypes

from handlers.start import authorized


async def finish_permission_animations(user_id, success=True):
    return None


async def permission_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query

    if not authorized(update, context):
        await query.answer("Access denied", show_alert=True)
        return

    await query.answer(
        "Permission ACP sudah tidak digunakan. Agent menggunakan Headless mode.",
        show_alert=True
    )
