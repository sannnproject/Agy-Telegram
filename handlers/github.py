from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from core.github_auth import GitHubAuth
from core.github_client import GitHubClient, GitHubAPIError
from core.git_manager import GitManager, GitManagerError


auth = GitHubAuth()
git_manager = GitManager()

PER_PAGE = 10


def is_authorized(update, context):
    user = update.effective_user

    if not user:
        return False

    config = context.application.bot_data["config"]

    return user.id in config.get("authorized_users", [])


def is_private_chat(update):
    return (
        update.effective_chat
        and update.effective_chat.type == "private"
    )


def dashboard_keyboard(connected=False):
    buttons = []

    if connected:
        buttons.extend([
            [
                InlineKeyboardButton(
                    "Repositories",
                    callback_data="gh:repos:1"
                )
            ],
            [
                InlineKeyboardButton(
                    "Search Repository",
                    callback_data="gh:search"
                )
            ],
            [
                InlineKeyboardButton(
                    "Disconnect GitHub",
                    callback_data="gh:disconnect"
                )
            ]
        ])
    else:
        buttons.append([
            InlineKeyboardButton(
                "Connect GitHub",
                callback_data="gh:connect"
            )
        ])

    return InlineKeyboardMarkup(buttons)


async def github_command(update, context):
    if not is_authorized(update, context):
        return

    if not is_private_chat(update):
        await update.effective_message.reply_text(
            "Gunakan /github melalui private chat."
        )
        return

    if not auth.is_connected(update.effective_user.id):
        await update.effective_message.reply_text(
            "SANN404 AGENT - GITHUB\n\n"
            "Status: Not Connected\n\n"
            "Hubungkan akun GitHub untuk mengakses repository.",
            reply_markup=dashboard_keyboard()
        )
        return

    client = GitHubClient(
        auth.get_token(update.effective_user.id)
    )

    try:
        account = await client.get_user()

        await update.effective_message.reply_text(
            "SANN404 AGENT - GITHUB\n\n"
            f"Account: {account.get('login')}\n"
            f"Name: {account.get('name') or '-'}\n"
            f"Public Repositories: {account.get('public_repos', 0)}\n"
            f"Profile: {account.get('html_url')}\n\n"
            "Status: Connected",
            reply_markup=dashboard_keyboard(True),
            disable_web_page_preview=True
        )

    except GitHubAPIError as error:
        await update.effective_message.reply_text(
            f"Gagal mengakses GitHub:\n{error}"
        )

    finally:
        await client.close()


async def show_repositories(
    update,
    context,
    page=1,
    search_query=None,
    edit=False
):
    user_id = update.effective_user.id
    token = auth.get_token(user_id)

    if not token:
        await update.effective_message.reply_text(
            "Hubungkan GitHub terlebih dahulu."
        )
        return

    client = GitHubClient(token)

    try:
        if search_query:
            result = await client.search_repositories(
                search_query,
                page=page,
                per_page=PER_PAGE
            )

            repositories = result.get("items", [])
            total = result.get("total_count", 0)

        else:
            repositories = await client.list_repositories(
                page=page,
                per_page=PER_PAGE
            )

            total = None

    except GitHubAPIError as error:
        if edit:
            await update.callback_query.edit_message_text(
                f"Gagal mengambil repository:\n{error}"
            )
        else:
            await update.effective_message.reply_text(
                f"Gagal mengambil repository:\n{error}"
            )

        return

    finally:
        await client.close()

    context.user_data["github_repo_page"] = [
        {
            "full_name": repo.get("full_name"),
            "private": repo.get("private", False),
            "html_url": repo.get("html_url"),
            "default_branch": repo.get("default_branch")
        }
        for repo in repositories
    ]

    context.user_data["github_search_query"] = search_query

    buttons = []

    for index, repo in enumerate(repositories):
        visibility = (
            "Private" if repo["private"] else "Public"
        )

        buttons.append([
            InlineKeyboardButton(
                f"{repo['full_name']} [{visibility}]",
                callback_data=f"gh:select:{index}"
            )
        ])

    navigation = []

    if page > 1:
        navigation.append(
            InlineKeyboardButton(
                "Previous",
                callback_data=f"gh:page:{page - 1}"
            )
        )

    has_next = (
        len(repositories) == PER_PAGE
        if total is None
        else page * PER_PAGE < total
    )

    if has_next:
        navigation.append(
            InlineKeyboardButton(
                "Next",
                callback_data=f"gh:page:{page + 1}"
            )
        )

    if navigation:
        buttons.append(navigation)

    buttons.append([
        InlineKeyboardButton(
            "Back to GitHub",
            callback_data="gh:home"
        )
    ])

    title = (
        "GITHUB REPOSITORIES\n\n"
        f"Page: {page}\n"
        f"Displayed: {len(repositories)}"
    )

    if search_query:
        title = (
            "GITHUB SEARCH RESULTS\n\n"
            f"Query: {search_query}\n"
            f"Results: {total}\n"
            f"Page: {page}"
        )

    if not repositories:
        title += "\n\nTidak ada repository ditemukan."

    keyboard = InlineKeyboardMarkup(buttons)

    if edit:
        await update.callback_query.edit_message_text(
            title,
            reply_markup=keyboard
        )
    else:
        await update.effective_message.reply_text(
            title,
            reply_markup=keyboard
        )


async def github_callback(update, context):
    query = update.callback_query

    await query.answer()

    if not is_authorized(update, context):
        return

    if not is_private_chat(update):
        return

    data = query.data
    user_id = update.effective_user.id

    if data == "gh:connect":
        context.user_data["github_waiting_token"] = True

        await query.message.reply_text(
            "GITHUB AUTHENTICATION\n\n"
            "Masukkan GitHub Personal Access Token Classic.\n\n"
            "Scope yang disarankan:\n"
            "- repo\n"
            "- read:user (opsional)\n\n"
            "Token akan divalidasi sebelum disimpan."
        )
        return

    if data == "gh:home":
        await github_command(update, context)
        return

    if data == "gh:disconnect":
        auth.remove_token(user_id)

        context.user_data.pop(
            "github_selected_repository",
            None
        )

        await query.edit_message_text(
            "GitHub berhasil diputus dari SANN404 AGENT."
        )
        return

    if data == "gh:repos:1":
        await show_repositories(
            update,
            context,
            page=1,
            edit=True
        )
        return

    if data == "gh:search":
        context.user_data["github_waiting_search"] = True

        await query.message.reply_text(
            "Kirim nama repository atau kata kunci pencarian."
        )
        return

    if data.startswith("gh:page:"):
        page = int(data.split(":")[2])

        await show_repositories(
            update,
            context,
            page=page,
            search_query=context.user_data.get(
                "github_search_query"
            ),
            edit=True
        )
        return

    if data.startswith("gh:select:"):
        index = int(data.split(":")[2])

        repositories = context.user_data.get(
            "github_repo_page",
            []
        )

        if index < 0 or index >= len(repositories):
            await query.message.reply_text(
                "Repository tidak ditemukan. Muat ulang daftar."
            )
            return

        repository = repositories[index]

        context.user_data[
            "github_selected_repository"
        ] = repository

        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "Clone & Open AI Agent",
                    callback_data="gh:clone"
                )
            ],
            [
                InlineKeyboardButton(
                    "Back to Repositories",
                    callback_data="gh:repos:1"
                )
            ]
        ])

        await query.message.reply_text(
            "REPOSITORY SELECTED\n\n"
            f"Repository: {repository['full_name']}\n"
            f"Visibility: "
            f"{'Private' if repository['private'] else 'Public'}\n"
            f"Default Branch: {repository['default_branch']}\n"
            f"URL: {repository['html_url']}\n\n"
            "Pilih tindakan berikut:",
            reply_markup=keyboard,
            disable_web_page_preview=True
        )
        return

    if data == "gh:clone":
        repository = context.user_data.get(
            "github_selected_repository"
        )

        if not repository:
            await query.message.reply_text(
                "Pilih repository terlebih dahulu."
            )
            return

        token = auth.get_token(user_id)

        if not token:
            await query.message.reply_text(
                "GitHub belum terhubung."
            )
            return

        await query.edit_message_text(
            "CLONING REPOSITORY\n\n"
            f"Repository: {repository['full_name']}\n\n"
            "Mohon tunggu. Proses clone sedang berjalan."
        )

        try:
            result = await git_manager.clone_repository(
                user_id=user_id,
                full_name=repository["full_name"],
                token=token
            )

            manager = context.application.bot_data.get(
                "session_manager"
            )

            if not manager:
                raise RuntimeError(
                    "Session Manager belum diinisialisasi."
                )

            agent = await manager.open_workspace(
                user_id=user_id,
                workspace=result["path"],
                repository=repository["full_name"]
            )

            clone_status = (
                "Repository sudah tersedia secara lokal."
                if result["already_cloned"]
                else "Repository berhasil di-clone."
            )

            await query.message.reply_text(
                "AI AGENT WORKSPACE ACTIVE\n\n"
                f"Repository: {repository['full_name']}\n"
                f"Workspace: {agent['workspace']}\n"
                f"Session: {agent['session_id']}\n\n"
                f"{clone_status}\n\n"
                "Antigravity Headless siap digunakan di dalam "
                "repository tersebut.\n\n"
                "Sekarang kamu bisa mengirim instruksi coding "
                "langsung melalui Telegram."
            )

        except (
            GitManagerError,
            GitHubAPIError,
            PermissionError,
            ValueError,
            RuntimeError
        ) as error:
            await query.message.reply_text(
                f"Gagal membuka repository:\n{error}"
            )

        except Exception as error:
            await query.message.reply_text(
                f"Terjadi kesalahan:\n{type(error).__name__}: {error}"
            )

        return


async def github_message(update, context):
    if not is_authorized(update, context):
        return

    if not is_private_chat(update):
        return

    message = update.effective_message

    if not message or not message.text:
        return

    user_id = update.effective_user.id

    if context.user_data.get("github_waiting_token"):
        token = message.text.strip()

        context.user_data.pop(
            "github_waiting_token",
            None
        )

        try:
            await message.delete()
        except Exception:
            pass

        client = None

        try:
            client = GitHubClient(token)

            account = await client.get_user()

            auth.save_token(user_id, token)

            await message.reply_text(
                "GITHUB CONNECTED SUCCESSFULLY\n\n"
                f"Account: {account.get('login')}\n"
                f"Name: {account.get('name') or '-'}\n"
                f"Public Repositories: {account.get('public_repos', 0)}\n\n"
                "Token berhasil divalidasi dan disimpan secara lokal.\n"
                "Gunakan /github untuk membuka dashboard."
            )

        except GitHubAPIError as error:
            await message.reply_text(
                f"Gagal menghubungkan GitHub:\n{error}"
            )

        except ValueError as error:
            await message.reply_text(
                f"Token tidak valid:\n{error}"
            )

        finally:
            if client:
                await client.close()

        return

    if context.user_data.get("github_waiting_search"):
        search_query = message.text.strip()

        context.user_data.pop(
            "github_waiting_search",
            None
        )

        if len(search_query) < 2:
            await message.reply_text(
                "Masukkan minimal 2 karakter."
            )
            return

        await show_repositories(
            update,
            context,
            page=1,
            search_query=search_query
        )
