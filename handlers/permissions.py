import asyncio
from contextlib import suppress

from telegram import Update
from telegram.ext import ContextTypes
from telegram.error import BadRequest

from handlers.start import authorized


PERMISSION_ANIMATIONS = {}

FRAMES = [
    "⠋", "⠙", "⠹", "⠸", "⠼",
    "⠴", "⠦", "⠧", "⠇", "⠏"
]


async def safe_edit(message, text):
    try:
        await message.edit_text(
            text,
            reply_markup=None
        )
        return True

    except BadRequest as error:
        if "Message is not modified" in str(error):
            return False

        raise


async def animate_permission(
    request_id,
    message,
    user_id
):
    index = 0

    try:
        while True:
            frame = FRAMES[index % len(FRAMES)]

            text = (
                f"{frame} SANN404 AGENT\n\n"
                "PERMISSION APPROVED\n\n"
                "Izin berhasil diterima.\n"
                "Agent sedang melanjutkan pekerjaan.\n\n"
                "Mohon tunggu..."
            )

            await safe_edit(message, text)

            index += 1

            await asyncio.sleep(0.8)

    except asyncio.CancelledError:
        raise

    except Exception as error:
        print(
            "[PERMISSION ANIMATION ERROR]",
            repr(error)
        )


async def finish_permission_animations(
    user_id,
    success=True
):
    user_id = str(user_id)

    completed = []

    for request_id, item in list(
        PERMISSION_ANIMATIONS.items()
    ):
        if item["user_id"] != user_id:
            continue

        PERMISSION_ANIMATIONS.pop(
            request_id,
            None
        )

        task = item["task"]

        task.cancel()

        with suppress(asyncio.CancelledError):
            await task

        completed.append(item["message"])

    final_text = (
        "✓ SANN404 AGENT\n\n"
        "Agent berhasil menyelesaikan pekerjaan."
        if success
        else
        "✕ SANN404 AGENT\n\n"
        "Proses agent berhenti karena terjadi kesalahan."
    )

    for message in completed:
        try:
            await safe_edit(
                message,
                final_text
            )

        except Exception as error:
            print(
                "[PERMISSION FINAL MESSAGE ERROR]",
                repr(error)
            )


async def permission_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query

    if not authorized(update, context):
        await query.answer(
            "Access denied",
            show_alert=True
        )
        return

    await query.answer()

    try:
        _, request_id, action = query.data.split("|", 2)

    except ValueError:
        return

    manager = context.application.bot_data.get(
        "session_manager"
    )

    if not manager:
        return

    permission_manager = manager.permission_manager

    user_id = str(
        update.effective_user.id
    )

    if action == "reject":
        success = await permission_manager.reject(
            user_id,
            request_id
        )

        text = (
            "✕ SANN404 AGENT\n\n"
            "PERMISSION REJECTED\n\n"
            "Agent tidak mendapatkan izin."
            if success
            else
            "Permintaan izin sudah tidak tersedia."
        )

        try:
            await safe_edit(
                query.message,
                text
            )

        except Exception as error:
            print(
                "[PERMISSION REJECT ERROR]",
                repr(error)
            )

        return

    try:
        index = int(action)

    except ValueError:
        return

    pending = await permission_manager.get_pending(
        user_id
    )

    request = next(
        (
            item
            for item in pending
            if item["request_id"] == request_id
        ),
        None
    )

    if not request:
        await safe_edit(
            query.message,
            "Permintaan izin sudah tidak tersedia."
        )
        return

    options = request["options"]

    if index < 0 or index >= len(options):
        await safe_edit(
            query.message,
            "Pilihan izin tidak valid."
        )
        return

    option = options[index]

    option_id = option.get("optionId")

    if not option_id:
        await safe_edit(
            query.message,
            "Pilihan izin tidak memiliki optionId."
        )
        return

    success = await permission_manager.approve(
        user_id,
        request_id,
        option_id
    )

    if not success:
        await safe_edit(
            query.message,
            "Permintaan izin sudah tidak tersedia."
        )
        return

    # Hilangkan seluruh tombol dan tampilkan loading.
    try:
        await safe_edit(
            query.message,
            "⠋ SANN404 AGENT\n\n"
            "PERMISSION APPROVED\n\n"
            "Izin berhasil diterima.\n"
            "Agent sedang melanjutkan pekerjaan.\n\n"
            "Mohon tunggu..."
        )

    except Exception as error:
        print(
            "[PERMISSION APPROVED MESSAGE ERROR]",
            repr(error)
        )
        return

    # Jalankan animasi sampai prompt selesai.
    task = asyncio.create_task(
        animate_permission(
            request_id,
            query.message,
            user_id
        )
    )

    PERMISSION_ANIMATIONS[request_id] = {
        "user_id": user_id,
        "message": query.message,
        "task": task
    }
