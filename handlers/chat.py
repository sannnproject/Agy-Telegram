import asyncio
import re
import time

from contextlib import suppress
from pathlib import Path
from urllib.parse import urlparse, unquote

from telegram import Update
from telegram.ext import ContextTypes
from telegram.error import BadRequest

from handlers.start import authorized
from handlers.permissions import finish_permission_animations
from handlers.skills import build_skill_prompt
from core.skill_installer import SkillInstaller


CHAT_LOCKS = {}

SPINNER_FRAMES = [
    "⠋", "⠙", "⠹", "⠸", "⠼",
    "⠴", "⠦", "⠧", "⠇", "⠏"
]

skill_installer = SkillInstaller()

FILE_URL_PATTERN = re.compile(
    r'file://[^\s<>"`]+'
)

ABSOLUTE_PATH_PATTERN = re.compile(
    r'(?<![\w:])/(?:[^\s<>"`]+)'
)

GITHUB_PATTERN = re.compile(
    r'https?://github\.com/[^\s<>"`]+',
    re.IGNORECASE
)


def split_text(text, limit=3500):
    parts = []
    current = ""

    for line in text.splitlines(keepends=True):
        while len(line) > limit:
            if current:
                parts.append(current)
                current = ""

            parts.append(line[:limit])
            line = line[limit:]

        if len(current) + len(line) > limit:
            if current:
                parts.append(current)

            current = line
        else:
            current += line

    if current:
        parts.append(current)

    return parts or ["Tidak ada laporan."]


async def safe_edit(message, text):
    try:
        await message.edit_text(text)
        return True

    except BadRequest as error:
        if "Message is not modified" in str(error):
            return False

        raise


async def send_long_message(message, text):
    for part in split_text(text):
        await message.reply_text(part)


async def loading_animation(message, client, finished):
    index = 0

    while not finished.is_set():
        frame = SPINNER_FRAMES[
            index % len(SPINNER_FRAMES)
        ]

        activity = getattr(
            client,
            "activity",
            "Sedang bekerja..."
        )

        text = (
            f"{frame} SANN404 AGENT\n\n"
            f"{activity}\n\n"
            "Mohon tunggu, proses masih berjalan."
        )

        try:
            await safe_edit(message, text)

        except Exception as error:
            print("[LOADING ERROR]", repr(error))

        index += 1
        await asyncio.sleep(0.8)


def extract_github_url(text):
    match = GITHUB_PATTERN.search(text)

    if not match:
        return None

    return match.group(0).rstrip(
        ".,;:!?)"
    )


def is_skill_install_request(text):
    lowered = text.lower()

    has_github = bool(
        GITHUB_PATTERN.search(text)
    )

    keywords = (
        "skill",
        "skills",
        "install",
        "pasang",
        "tambahkan",
        "tambah skill"
    )

    return (
        has_github
        and any(keyword in lowered for keyword in keywords)
    )


def extract_file_paths(text, workspace):
    workspace = Path(workspace).resolve()
    candidates = []

    for match in FILE_URL_PATTERN.findall(text):
        cleaned = match.rstrip(".,;:!?)")
        parsed = urlparse(cleaned)

        if parsed.scheme == "file":
            candidates.append(
                unquote(parsed.path)
            )

    for match in ABSOLUTE_PATH_PATTERN.findall(text):
        cleaned = match.rstrip(".,;:!?)")

        if not cleaned.startswith("file://"):
            candidates.append(cleaned)

    results = []
    seen = set()

    for candidate in candidates:
        try:
            path = Path(candidate).resolve(strict=True)
            path.relative_to(workspace)

            if not path.is_file():
                continue

            if path in seen:
                continue

            seen.add(path)
            results.append(path)

        except (OSError, ValueError):
            continue

    return results[:5]


async def send_generated_files(
    update,
    context,
    answer,
    workspace
):
    files = extract_file_paths(answer, workspace)

    for path in files:
        try:
            if path.stat().st_size > 49 * 1024 * 1024:
                await update.effective_message.reply_text(
                    f"File {path.name} terlalu besar untuk Telegram."
                )
                continue

            with path.open("rb") as file:
                await context.bot.send_document(
                    chat_id=update.effective_chat.id,
                    document=file,
                    filename=path.name,
                    caption=(
                        "File hasil pekerjaan SANN404 AGENT\n"
                        f"{path.name}"
                    )
                )

            print("[FILE SENT]", path.name)

        except Exception as error:
            print("[FILE SEND ERROR]", repr(error))

            await update.effective_message.reply_text(
                f"Gagal mengirim file {path.name}."
            )


async def handle_skill_install(update, text):
    url = extract_github_url(text)

    if not url:
        return

    status = await update.message.reply_text(
        "SANN404 AGENT\n\n"
        "Memulai instalasi skill dari GitHub..."
    )

    try:
        result = await skill_installer.install_from_github(url)

        installed = result["installed"]
        skipped = result["skipped"]

        lines = [
            "SANN404 AGENT - SKILL INSTALLER",
            "",
            f"Repository: {url}",
            f"Skill ditemukan: {result['total_found']}",
            f"Berhasil dipasang: {len(installed)}",
            "",
        ]

        if installed:
            lines.append("SKILL TERPASANG:")

            for item in installed:
                lines.append(f"- {item['name']}")
                lines.append(f"  {item['path']}")

        if skipped:
            lines.extend([
                "",
                "SKILL DILEWATI:"
            ])

            for item in skipped:
                lines.append(f"- {item}")

        if not installed:
            lines.extend([
                "",
                "Tidak ada skill baru yang berhasil dipasang."
            ])

        lines.extend([
            "",
            "Skill global Antigravity telah diproses.",
            "Mulai session baru agar skill terdeteksi."
        ])

        await safe_edit(
            status,
            "✓ Instalasi skill selesai diproses.\n"
            "Mengirim laporan..."
        )

        await send_long_message(
            update.message,
            "\n".join(lines)
        )

        await safe_edit(
            status,
            "✓ SANN404 AGENT\n\n"
            "Instalasi selesai.\n"
            f"Berhasil dipasang: {len(installed)}\n"
            f"Dilewati: {len(skipped)}"
        )

        print("[SKILL INSTALL]", result)

    except Exception as error:
        print("[SKILL INSTALL ERROR]", repr(error))

        try:
            await safe_edit(
                status,
                "✕ SANN404 AGENT\n\n"
                "Proses instalasi mengalami kesalahan."
            )

            await update.message.reply_text(
                "Detail error:\n"
                + str(error)[:3000]
            )

        except Exception as send_error:
            print(
                "[SKILL ERROR REPORT]",
                repr(send_error)
            )


async def chat_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not authorized(update, context):
        return

    user_id = str(update.effective_user.id)

    manager = context.application.bot_data[
        "session_manager"
    ]

    message_text = update.message.text

    # Instalasi skill dari GitHub.
    if is_skill_install_request(message_text):
        await handle_skill_install(
            update,
            message_text
        )
        return

    client = manager.get_agent(user_id)

    if not client:
        await update.message.reply_text(
            "Belum ada agent aktif.\n"
            "Gunakan /new untuk membuat agent baru."
        )
        return

    lock = CHAT_LOCKS.setdefault(
        user_id,
        asyncio.Lock()
    )

    if lock.locked():
        await update.message.reply_text(
            "Agent sedang memproses instruksi sebelumnya."
        )
        return

    async with lock:
        status_message = await update.message.reply_text(
            "⠋ SANN404 AGENT\n\nMenyiapkan agent..."
        )

        response_message = await update.message.reply_text(
            "Menunggu respons dari agent..."
        )

        response_buffer = []
        last_edit = 0

        finished = asyncio.Event()
        completed = False

        async def handle_update(method, params):
            nonlocal last_edit

            if method != "session/update":
                return

            if params.get("sessionId") != client.session_id:
                return

            data = params.get("update", {})
            update_type = data.get("sessionUpdate")

            if update_type == "tool_call":
                title = data.get(
                    "title",
                    "Menjalankan tindakan..."
                )

                client.activity = title

                print("[ACP TOOL]", title)
                return

            if update_type == "tool_call_update":
                title = data.get("title")
                status = data.get("status")

                if status == "in_progress":
                    client.activity = (
                        f"Menjalankan: {title or 'perintah'}"
                    )

                elif status == "completed":
                    client.activity = (
                        "Tindakan berhasil diselesaikan."
                    )

                elif status == "failed":
                    client.activity = (
                        "Tindakan mengalami kegagalan."
                    )

                return

            if update_type != "agent_message_chunk":
                return

            chunk = data.get(
                "content",
                {}
            ).get("text", "")

            if not chunk:
                return

            response_buffer.append(chunk)
            client.activity = "Menulis respons..."

            now = time.monotonic()

            if now - last_edit >= 1.0:
                current_text = "".join(response_buffer)

                try:
                    await safe_edit(
                        response_message,
                        current_text[-3500:]
                    )

                except Exception as error:
                    print(
                        "[MESSAGE UPDATE ERROR]",
                        repr(error)
                    )

                last_edit = now

        client.on_update = handle_update

        spinner_task = asyncio.create_task(
            loading_animation(
                status_message,
                client,
                finished
            )
        )

        try:
            # Ambil skill yang dipilih dari Skill Manager.
            skill_context = build_skill_prompt(
                int(user_id)
            )

            # Gabungkan instruksi skill dengan permintaan user.
            if skill_context:
                full_prompt = (
                    f"{skill_context}\n\n"
                    "[USER REQUEST]\n"
                    f"{message_text}"
                )

                client.activity = (
                    "Memuat skill dan menyiapkan instruksi..."
                )

                print("[SKILL] Active skill context loaded")

            else:
                full_prompt = message_text

            # Kirim prompt lengkap ke Antigravity ACP.
            await client.prompt(full_prompt)

            answer = "".join(
                response_buffer
            ).strip()

            if not answer:
                answer = (
                    "Agent menyelesaikan prompt, "
                    "tetapi tidak mengirim teks jawaban."
                )

            parts = split_text(answer)

            await safe_edit(
                response_message,
                parts[0]
            )

            for part in parts[1:]:
                await update.message.reply_text(part)

            # Auto File Delivery.
            agent_info = manager.get_agent_info(user_id)

            if agent_info:
                workspace = agent_info.get("workspace")

                if workspace:
                    await send_generated_files(
                        update,
                        context,
                        answer,
                        workspace
                    )

            completed = True
            client.activity = "Pekerjaan selesai."

            await safe_edit(
                status_message,
                "✓ SANN404 AGENT\n\n"
                "Pekerjaan berhasil diselesaikan."
            )

        except Exception as error:
            client.activity = "Terjadi kesalahan."

            print("[CHAT ERROR]", repr(error))

            try:
                await safe_edit(
                    status_message,
                    "✕ SANN404 AGENT\n\n"
                    "Terjadi kesalahan saat memproses instruksi."
                )

                await safe_edit(
                    response_message,
                    f"Detail kesalahan:\n{str(error)[:3000]}"
                )

            except Exception as edit_error:
                print(
                    "[ERROR MESSAGE]",
                    repr(edit_error)
                )

        finally:
            finished.set()

            spinner_task.cancel()

            with suppress(asyncio.CancelledError):
                await spinner_task

            client.on_update = None

            await finish_permission_animations(
                user_id,
                success=completed
            )
