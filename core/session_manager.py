import asyncio
import json

from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from core.acp_client import ACPClient
from core.permission_manager import PermissionManager


class SessionManager:

    def __init__(self, bot):
        self.bot = bot

        self.storage = Path("storage")
        self.workspace_root = self.storage / "workspaces"
        self.agents_file = self.storage / "agents.json"

        self.workspace_root.mkdir(
            parents=True,
            exist_ok=True
        )

        self.agents = {}
        self.clients = {}

        self.permission_manager = PermissionManager(
            timeout=300
        )

        self.lock = asyncio.Lock()

        self._load()

    def _load(self):
        if self.agents_file.exists():
            try:
                self.agents = json.loads(
                    self.agents_file.read_text()
                )
            except (json.JSONDecodeError, OSError):
                self.agents = {}

    def _save(self):
        temp_file = self.agents_file.with_suffix(".tmp")

        temp_file.write_text(
            json.dumps(self.agents, indent=2)
        )

        temp_file.replace(self.agents_file)

    async def _send_permission_request(
        self,
        user_id,
        request
    ):
        options = request.get("options", [])
        tool_call = request.get("tool_call", {})

        tool_name = (
            tool_call.get("title")
            or tool_call.get("name")
            or tool_call.get("kind")
            or "Agent Action"
        )

        keyboard = []

        for index, option in enumerate(options):
            label = (
                option.get("name")
                or option.get("title")
                or option.get("optionId")
                or f"Allow Option {index + 1}"
            )

            keyboard.append([
                InlineKeyboardButton(
                    str(label)[:60],
                    callback_data=(
                        f"perm|{request['request_id']}|{index}"
                    )
                )
            ])

        keyboard.append([
            InlineKeyboardButton(
                "Reject",
                callback_data=(
                    f"perm|{request['request_id']}|reject"
                )
            )
        ])

        details = json.dumps(
            tool_call,
            ensure_ascii=False,
            indent=2
        )

        if len(details) > 2500:
            details = details[:2500] + "\n..."

        text = (
            "SANN404 AGENT - PERMISSION REQUEST\n\n"
            f"Action: {tool_name}\n"
            f"Session: {request.get('session_id')}\n\n"
            "Agent meminta izin untuk menjalankan tindakan.\n\n"
            f"Details:\n{details}\n\n"
            "Pilih tindakan persetujuan:"
        )

        await self.bot.send_message(
            chat_id=int(user_id),
            text=text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    def _permission_handler(self, user_id):

        async def permission_handler(params):

            async def notify(request):
                await self._send_permission_request(
                    user_id,
                    request
                )

            return await self.permission_manager.request_permission(
                user_id,
                params,
                on_request=notify
            )

        return permission_handler

    async def create_agent(self, user_id):
        user_id = str(user_id)

        async with self.lock:

            if user_id in self.clients:
                return self.agents[user_id]

            workspace = self.workspace_root / user_id

            workspace.mkdir(
                parents=True,
                exist_ok=True
            )

            client = ACPClient(
                workspace=str(workspace),
                permission_handler=self._permission_handler(
                    user_id
                )
            )

            try:
                await client.start()

                session = await client.create_session()

                agent_data = {
                    "user_id": user_id,
                    "session_id": client.session_id,
                    "workspace": str(workspace.resolve()),
                    "repository": None,
                    "current_model": session.get(
                        "models", {}
                    ).get("currentModelId"),
                    "status": "active"
                }

                self.clients[user_id] = client
                self.agents[user_id] = agent_data

                self._save()

                return agent_data

            except Exception:
                await client.close()
                raise

    async def open_workspace(
        self,
        user_id,
        workspace,
        repository
    ):
        user_id = str(user_id)

        workspace = Path(workspace).resolve()

        allowed_root = (
            self.workspace_root / user_id / "repositories"
        ).resolve()

        if not workspace.is_relative_to(allowed_root):
            raise PermissionError(
                "Workspace repository tidak valid."
            )

        if not (workspace / ".git").is_dir():
            raise ValueError(
                "Direktori bukan repository Git."
            )

        async with self.lock:

            old_client = self.clients.pop(
                user_id,
                None
            )

            if old_client:
                await old_client.close()

            client = ACPClient(
                workspace=str(workspace),
                permission_handler=self._permission_handler(
                    user_id
                )
            )

            try:
                await client.start()

                session = await client.create_session()

                agent_data = {
                    "user_id": user_id,
                    "session_id": client.session_id,
                    "workspace": str(workspace),
                    "repository": repository,
                    "current_model": session.get(
                        "models", {}
                    ).get("currentModelId"),
                    "status": "active"
                }

                self.clients[user_id] = client
                self.agents[user_id] = agent_data

                self._save()

                return agent_data

            except Exception:
                await client.close()
                raise

    def get_agent(self, user_id):
        return self.clients.get(str(user_id))

    def get_agent_info(self, user_id):
        return self.agents.get(str(user_id))

    def list_agents(self):
        return list(self.agents.values())

    async def close_agent(self, user_id):
        user_id = str(user_id)

        async with self.lock:

            client = self.clients.pop(
                user_id,
                None
            )

            if client:
                await client.close()

            if user_id in self.agents:
                self.agents[user_id]["status"] = "stopped"
                self._save()

            return client is not None

    async def shutdown(self):
        for client in list(self.clients.values()):
            await client.close()

        self.clients.clear()
