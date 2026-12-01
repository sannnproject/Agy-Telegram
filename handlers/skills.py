import json
import re

from pathlib import Path

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from handlers.start import authorized


SKILLS_DIR = (
    Path.home()
    / ".gemini"
    / "config"
    / "skills"
)

SELECTION_FILE = Path("storage/skill_selections.json")

PAGE_SIZE = 8
MAX_SKILL_CHARS = 40000
MAX_TOTAL_CHARS = 80000


def load_selections():
    SELECTION_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not SELECTION_FILE.exists():
        return {}

    try:
        return json.loads(
            SELECTION_FILE.read_text(
                encoding="utf-8"
            )
        )

    except (json.JSONDecodeError, OSError):
        return {}


def save_selections(data):
    SELECTION_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary = SELECTION_FILE.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8"
    )

    temporary.replace(SELECTION_FILE)


def get_user_selection(user_id):
    data = load_selections()

    return data.get(
        str(user_id),
        {
            "mode": "auto",
            "selected": []
        }
    )


def update_user_selection(user_id, selection):
    data = load_selections()

    data[str(user_id)] = selection

    save_selections(data)


def list_installed_skills():
    SKILLS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    skills = []

    for folder in sorted(SKILLS_DIR.iterdir()):
        if not folder.is_dir() or folder.is_symlink():
            continue

        skill_file = folder / "SKILL.md"

        if not skill_file.is_file() or skill_file.is_symlink():
            continue

        try:
            content = skill_file.read_text(
                encoding="utf-8"
            )

            metadata = ""

            if content.startswith("---"):
                parts = content.split("---", 2)

                if len(parts) >= 3:
                    metadata = parts[1]

            name_match = re.search(
                r"(?m)^name:\s*[\"']?(.+?)[\"']?\s*$",
                metadata
            )

            description_match = re.search(
                r"(?m)^description:\s*(.+)$",
                metadata
            )

            name = (
                name_match.group(1).strip()
                if name_match
                else folder.name
            )

            description = (
                description_match.group(1).strip()
                if description_match
                else "Tidak ada deskripsi."
            )

            skills.append({
                "id": folder.name,
                "name": name,
                "description": description,
                "path": str(folder.resolve()),
                "file": skill_file
            })

        except (OSError, UnicodeError):
            continue

    return skills


def build_skill_menu(user_id, page=0):
    skills = list_installed_skills()

    selection = get_user_selection(user_id)

    selected = set(selection.get("selected", []))
    mode = selection.get("mode", "auto")

    total = len(skills)

    max_page = max(
        0,
        (total - 1) // PAGE_SIZE
    )

    page = max(
        0,
        min(page, max_page)
    )

    start = page * PAGE_SIZE
    current = skills[start:start + PAGE_SIZE]

    lines = [
        "SANN404 AGENT - SKILL MANAGER",
        "",
        f"Total skill tersedia: {total}",
        f"Mode: {'AUTO' if mode == 'auto' else 'MANUAL'}",
        f"Skill dipilih: {len(selected)}",
        "",
        "Pilih skill yang ingin digunakan:"
    ]

    keyboard = []

    for index, skill in enumerate(current):
        checked = skill["id"] in selected

        icon = "✓" if checked else "○"

        label = (
            f"{icon} {skill['name']}"
        )[:60]

        keyboard.append([
            InlineKeyboardButton(
                label,
                callback_data=f"sk:toggle:{page}:{index}"
            )
        ])

        lines.append(
            f"{icon} {skill['name']}"
        )

        lines.append(
            f"   {skill['description'][:100]}"
        )

    if not current:
        lines.append(
            "\nBelum ada skill yang terinstal."
        )

    keyboard.append([
        InlineKeyboardButton(
            "AUTO MODE",
            callback_data="sk:auto"
        ),
        InlineKeyboardButton(
            "CLEAR",
            callback_data="sk:clear"
        )
    ])

    navigation = []

    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                "← Sebelumnya",
                callback_data=f"sk:page:{page - 1}"
            )
        )

    if page < max_page:
        navigation.append(
            InlineKeyboardButton(
                "Selanjutnya →",
                callback_data=f"sk:page:{page + 1}"
            )
        )

    if navigation:
        keyboard.append(navigation)

    keyboard.append([
        InlineKeyboardButton(
            "Tutup",
            callback_data="sk:close"
        )
    ])

    lines.extend([
        "",
        f"Halaman {page + 1}/{max_page + 1}",
        "",
        "Tekan tombol skill untuk memilih atau membatalkan."
    ])

    return (
        "\n".join(lines),
        InlineKeyboardMarkup(keyboard)
    )


async def skill_command(update, context):
    if not authorized(update, context):
        return

    text, keyboard = build_skill_menu(
        update.effective_user.id
    )

    await update.effective_message.reply_text(
        text,
        reply_markup=keyboard
    )


async def skill_callback(update, context):
    query = update.callback_query

    if not authorized(update, context):
        await query.answer(
            "Akses ditolak.",
            show_alert=True
        )
        return

    user_id = str(query.from_user.id)
    data = query.data.split(":")

    selection = get_user_selection(user_id)

    try:
        action = data[1]

        if action == "toggle":
            page = int(data[2])
            index = int(data[3])

            skills = list_installed_skills()

            position = page * PAGE_SIZE + index

            if position >= len(skills):
                raise ValueError("Skill tidak ditemukan.")

            skill_id = skills[position]["id"]

            selected = set(
                selection.get("selected", [])
            )

            if skill_id in selected:
                selected.remove(skill_id)
            else:
                selected.add(skill_id)

            selection["selected"] = sorted(selected)
            selection["mode"] = (
                "manual" if selected else "auto"
            )

            update_user_selection(
                user_id,
                selection
            )

            await query.answer(
                "Pilihan skill diperbarui."
            )

            page_to_show = page

        elif action == "page":
            page_to_show = int(data[2])

            await query.answer()

        elif action == "auto":
            selection = {
                "mode": "auto",
                "selected": []
            }

            update_user_selection(
                user_id,
                selection
            )

            page_to_show = 0

            await query.answer(
                "Auto Mode diaktifkan."
            )

        elif action == "clear":
            selection = {
                "mode": "manual",
                "selected": []
            }

            update_user_selection(
                user_id,
                selection
            )

            page_to_show = 0

            await query.answer(
                "Semua pilihan skill dihapus."
            )

        elif action == "close":
            await query.answer()

            await query.edit_message_text(
                "Skill Manager ditutup."
            )
            return

        else:
            await query.answer(
                "Aksi tidak dikenal."
            )
            return

        text, keyboard = build_skill_menu(
            user_id,
            page_to_show
        )

        await query.edit_message_text(
            text,
            reply_markup=keyboard
        )

    except Exception as error:
        print(
            "[SKILL CALLBACK ERROR]",
            repr(error)
        )

        await query.answer(
            "Gagal memperbarui pilihan skill.",
            show_alert=True
        )


def build_skill_prompt(user_id):
    selection = get_user_selection(user_id)

    mode = selection.get("mode", "auto")
    selected = selection.get("selected", [])

    if mode == "auto":
        return (
            "\n\n[SANN404 SKILL MODE: AUTO]\n"
            "Gunakan kemampuan dan skill Antigravity yang "
            "paling relevan dengan instruksi pengguna. "
            "Jika tersedia skill global yang sesuai, "
            "gunakan skill tersebut.\n"
        )

    if not selected:
        return ""

    skills = list_installed_skills()

    skill_map = {
        skill["id"]: skill
        for skill in skills
    }

    sections = []
    total_chars = 0

    for skill_id in selected:
        skill = skill_map.get(skill_id)

        if not skill:
            continue

        try:
            content = skill["file"].read_text(
                encoding="utf-8"
            )

        except (OSError, UnicodeError):
            continue

        if len(content) > MAX_SKILL_CHARS:
            sections.append(
                f"\n[SKILL DILEWATI: {skill['name']}]\n"
                "SKILL.md melebihi batas ukuran konteks."
            )
            continue

        if total_chars + len(content) > MAX_TOTAL_CHARS:
            sections.append(
                "\nBatas total konteks skill tercapai."
            )
            break

        total_chars += len(content)

        sections.append(
            f"\n{'=' * 50}\n"
            f"ACTIVE SKILL: {skill['name']}\n"
            f"SKILL DIRECTORY: {skill['path']}\n"
            f"{'=' * 50}\n"
            f"{content}\n"
            "Gunakan instruksi skill ini untuk tugas yang "
            "relevan. Jika SKILL.md merujuk file pendukung, "
            "baca file tersebut dari direktori skill di atas.\n"
        )

    if not sections:
        return ""

    return (
        "\n\n[SANN404 ACTIVE SKILLS]\n"
        "Skill berikut dipilih secara manual oleh pengguna.\n"
        + "\n".join(sections)
        + "\n[END ACTIVE SKILLS]\n"
    )
