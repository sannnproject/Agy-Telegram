import asyncio
import json
from pathlib import Path

from core.agent_client import AgentClient


class SessionManager:
    def __init__(self, bot):
        self.bot = bot
        self.base_dir = Path(__file__).resolve().parent.parent
        self.storage = self.base_dir / "storage"
        self.workspace_root = self.storage / "workspaces"
        self.agents_file = self.storage / "agents.json"
        self.core_binary = self.base_dir / "bin" / "sann404-agent-core"

        self.workspace_root.mkdir(parents=True, exist_ok=True)
        self.agents_file.parent.mkdir(parents=True, exist_ok=True)

        self.agents = {}
        self.clients = {}
        self.lock = asyncio.Lock()

        self._load()

    def _load(self):
        if self.agents_file.exists():
            try:
                self.agents = json.loads(
                    self.agents_file.read_text(encoding="utf-8")
                )
            except (json.JSONDecodeError, OSError):
                self.agents = {}

    def _save(self):
        temp_file = self.agents_file.with_suffix(".tmp")
        temp_file.write_text(
            json.dumps(self.agents, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        temp_file.replace(self.agents_file)

    def _build_agent(self, user_id, workspace, repository=None):
        return AgentClient(
            workspace=str(workspace),
            core_binary=str(self.core_binary),
        )

    async def restore_agents(self):
        restored = 0

        async with self.lock:
            for user_id, info in list(self.agents.items()):
                if info.get("status") != "active":
                    continue

                workspace = Path(
                    info.get("workspace", "")
                ).expanduser().resolve()

                if not workspace.is_dir():
                    print(
                        f"[RESTORE SKIP] Workspace tidak ditemukan: {user_id}"
                    )
                    continue

                client = self._build_agent(
                    user_id,
                    workspace,
                    info.get("repository"),
                )

                client.session_id = info.get("session_id")

                try:
                    await client.start()
                    await client.create_session()

                    self.clients[user_id] = client
                    info["engine"] = "antigravity-headless"
                    self.agents[user_id] = info

                    restored += 1
                    print(f"[RESTORE OK] Agent {user_id}")

                except Exception as error:
                    await client.close()
                    print(f"[RESTORE ERROR] {user_id}: {error}")

            self._save()

        print(f"[OK] Restored {restored} Headless agent(s)")
        return restored

    async def _create(self, user_id, workspace, repository=None):
        client = self._build_agent(user_id, workspace, repository)

        try:
            await client.start()
            session = await client.create_session()

            agent_data = {
                "user_id": user_id,
                "session_id": session.get("conversation_id"),
                "workspace": str(Path(workspace).resolve()),
                "repository": repository,
                "current_model": None,
                "status": "active",
                "engine": "antigravity-headless",
            }

            self.clients[user_id] = client
            self.agents[user_id] = agent_data
            self._save()

            return agent_data

        except Exception:
            await client.close()
            raise

    async def create_agent(self, user_id):
        user_id = str(user_id)

        async with self.lock:
            old_client = self.clients.pop(user_id, None)

            if old_client:
                await old_client.close()

            workspace = self.workspace_root / user_id
            workspace.mkdir(parents=True, exist_ok=True)

            return await self._create(user_id, workspace)

    async def open_workspace(self, user_id, workspace, repository):
        user_id = str(user_id)
        workspace = Path(workspace).resolve()

        allowed_root = (
            self.workspace_root / user_id / "repositories"
        ).resolve()

        if not workspace.is_relative_to(allowed_root):
            raise PermissionError("Workspace repository tidak valid.")

        if not (workspace / ".git").is_dir():
            raise ValueError("Direktori bukan repository Git.")

        async with self.lock:
            old_client = self.clients.pop(user_id, None)

            if old_client:
                await old_client.close()

            return await self._create(
                user_id,
                workspace,
                repository,
            )

    def get_agent(self, user_id):
        return self.clients.get(str(user_id))

    def get_agent_info(self, user_id):
        user_id = str(user_id)
        info = self.agents.get(user_id)

        if info:
            client = self.clients.get(user_id)

            if client and client.session_id:
                info["session_id"] = client.session_id
                self._save()

        return info

    def list_agents(self):
        return list(self.agents.values())

    async def close_agent(self, user_id):
        user_id = str(user_id)

        async with self.lock:
            client = self.clients.pop(user_id, None)

            if client:
                await client.close()

            if user_id in self.agents:
                self.agents[user_id]["status"] = "stopped"
                self._save()

            return client is not None

    async def shutdown(self):
        clients = list(self.clients.values())

        for client in clients:
            try:
                await client.close()
            except Exception as error:
                print("[SHUTDOWN ERROR]", repr(error))

        self.clients.clear()
