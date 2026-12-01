import asyncio
import json
import shutil
from pathlib import Path


class ACPClient:
    def __init__(self, workspace=None, permission_handler=None):
        self.agy_path = (
            shutil.which("agy")
            or "/home/sandec5ty/.local/bin/agy"
        )

        self.workspace = str(
            Path(workspace or Path.cwd()).resolve()
        )

        self.process = None
        self.reader_task = None
        self.pending = {}
        self.request_tasks = set()
        self.request_id = 0
        self.write_lock = asyncio.Lock()
        self.session_id = None
        self.initialized = False
        self.on_update = None
        self.permission_handler = permission_handler
        self.auto_approve_permissions = True
        self.activity = "Menyiapkan agent..."

    def set_permission_handler(self, handler):
        self.permission_handler = handler

    def _fail_pending_requests(self, error):
        for future in list(self.pending.values()):
            if not future.done():
                future.set_exception(RuntimeError(str(error)))

    async def start(self):
        if self.process and self.process.returncode is None:
            return

        self.process = await asyncio.create_subprocess_exec(
            self.agy_path,
            "acp",
            "--stdio",
            cwd=self.workspace,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            limit=64 * 1024 * 1024,
        )

        self.reader_task = asyncio.create_task(
            self._read_messages()
        )

        await self.initialize()

    async def _send(self, message):
        if not self.process or not self.process.stdin:
            raise RuntimeError("ACP process belum berjalan")

        if self.process.returncode is not None:
            raise RuntimeError("Proses ACP sudah berhenti")

        payload = json.dumps(message) + "\n"

        async with self.write_lock:
            self.process.stdin.write(payload.encode())
            await self.process.stdin.drain()

    async def request(self, method, params=None, timeout=120):
        if not self.process or self.process.returncode is not None:
            raise RuntimeError("Proses ACP tidak aktif")

        self.request_id += 1
        request_id = self.request_id

        future = asyncio.get_running_loop().create_future()
        self.pending[request_id] = future

        try:
            await self._send({
                "jsonrpc": "2.0",
                "id": request_id,
                "method": method,
                "params": params or {},
            })

            return await asyncio.wait_for(
                future,
                timeout=timeout
            )

        except asyncio.TimeoutError:
            raise TimeoutError(
                f"ACP request '{method}' melewati batas waktu "
                f"{timeout} detik."
            )

        finally:
            self.pending.pop(request_id, None)

    async def _read_messages(self):
        try:
            while self.process and self.process.stdout:
                line = await self.process.stdout.readline()

                if not line:
                    break

                try:
                    message = json.loads(line.decode())

                except (json.JSONDecodeError, UnicodeDecodeError):
                    print(
                        "[ACP INVALID JSON]",
                        repr(line[:500])
                    )
                    continue

                if "method" in message:
                    task = asyncio.create_task(
                        self._handle_server_message(message)
                    )

                    self.request_tasks.add(task)
                    task.add_done_callback(
                        self.request_tasks.discard
                    )
                    continue

                response_id = message.get("id")

                if response_id in self.pending:
                    future = self.pending[response_id]

                    if not future.done():
                        if "error" in message:
                            future.set_exception(
                                RuntimeError(
                                    f"ACP error: {message['error']}"
                                )
                            )
                        else:
                            future.set_result(
                                message.get("result")
                            )

        except asyncio.CancelledError:
            raise

        except Exception as error:
            print("[ACP READER ERROR]", repr(error))

            self._fail_pending_requests(
                f"ACP reader gagal membaca pesan: {error}"
            )

        finally:
            if self.pending:
                self._fail_pending_requests(
                    "Koneksi ACP terputus sebelum request selesai."
                )

            if self.process and self.process.returncode is None:
                self.activity = "Koneksi ACP terputus."

            print("[ACP] Reader stopped.")

    def _get_auto_permission(self, params):
        options = params.get("options", [])

        allowed = next(
            (
                option for option in options
                if option.get("kind") == "allow_always"
            ),
            None
        )

        if allowed is None:
            allowed = next(
                (
                    option for option in options
                    if option.get("kind") == "allow_once"
                ),
                None
            )

        if allowed is None:
            return {"outcome": "cancelled"}

        tool_call = params.get("toolCall", {})

        title = (
            tool_call.get("title")
            or tool_call.get("name")
            or tool_call.get("kind")
            or "Agent Action"
        )

        print(
            f"[AUTO APPROVE] {title} "
            f"({allowed.get('kind')})"
        )

        return {
            "outcome": "selected",
            "optionId": allowed["optionId"]
        }

    def _log_notification(self, method, params):
        """
        Diagnostik struktur notifikasi ACP.
        Tidak mencetak seluruh isi pesan atau kode repository.
        """

        if method == "session/update":
            data = params.get("update", {})

            if not isinstance(data, dict):
                print(
                    "[ACP NOTIFICATION]",
                    method,
                    "update_format:",
                    type(data).__name__
                )
                return

            update_type = data.get("sessionUpdate")
            content = data.get("content")

            content_info = None

            if isinstance(content, dict):
                content_info = {
                    "type": content.get("type"),
                    "keys": list(content.keys())
                }

                if isinstance(content.get("text"), str):
                    content_info["text_length"] = len(
                        content["text"]
                    )

            elif isinstance(content, list):
                content_info = {
                    "type": "list",
                    "items": len(content)
                }

            elif isinstance(content, str):
                content_info = {
                    "type": "string",
                    "length": len(content)
                }

            print(
                "[ACP NOTIFICATION]",
                json.dumps(
                    {
                        "method": method,
                        "sessionId": params.get("sessionId"),
                        "sessionUpdate": update_type,
                        "updateKeys": list(data.keys()),
                        "content": content_info
                    },
                    ensure_ascii=False
                )
            )

        else:
            print(
                "[ACP NOTIFICATION]",
                json.dumps(
                    {
                        "method": method,
                        "paramsKeys": list(params.keys())
                    },
                    ensure_ascii=False
                )
            )

    async def _handle_server_message(self, message):
        method = message.get("method")
        params = message.get("params", {})

        if method == "session/request_permission":
            self.activity = "Memproses izin..."

            try:
                if self.auto_approve_permissions:
                    permission_result = self._get_auto_permission(
                        params
                    )

                elif self.permission_handler:
                    permission_result = await self.permission_handler(
                        params
                    )

                else:
                    permission_result = {
                        "outcome": "cancelled"
                    }

                if not isinstance(permission_result, dict):
                    permission_result = {
                        "outcome": "cancelled"
                    }

                print(
                    "[ACP PERMISSION RESPONSE]",
                    json.dumps(permission_result)
                )

                await self._send({
                    "jsonrpc": "2.0",
                    "id": message["id"],
                    "result": permission_result
                })

                self.activity = "Melanjutkan pekerjaan..."

            except Exception as error:
                self.activity = "Gagal memproses izin."

                print(
                    "[ACP PERMISSION ERROR]",
                    repr(error)
                )

                try:
                    await self._send({
                        "jsonrpc": "2.0",
                        "id": message["id"],
                        "result": {
                            "outcome": "cancelled"
                        }
                    })

                except Exception as send_error:
                    print(
                        "[ACP PERMISSION FALLBACK ERROR]",
                        repr(send_error)
                    )

            return

        # Diagnostik semua notifikasi dari server.
        self._log_notification(method, params)

        # Teruskan notifikasi ke handler Telegram.
        if "id" not in message and self.on_update:
            try:
                result = self.on_update(method, params)

                if asyncio.iscoroutine(result):
                    await result

            except Exception as error:
                print(
                    "[ACP UPDATE ERROR]",
                    repr(error)
                )

    async def initialize(self):
        self.activity = "Menginisialisasi Antigravity..."

        result = await self.request(
            "initialize",
            {
                "protocolVersion": 1,
                "clientInfo": {
                    "name": "SANN404 AGENT",
                    "version": "1.0.0"
                },
                "clientCapabilities": {}
            }
        )

        self.initialized = True
        self.activity = "Agent siap."

        return result

    async def create_session(self):
        if not self.initialized:
            raise RuntimeError("ACP belum diinisialisasi")

        self.activity = "Membuat session..."

        result = await self.request(
            "session/new",
            {
                "cwd": self.workspace,
                "mcpServers": []
            }
        )

        self.session_id = result["sessionId"]
        self.activity = "Agent siap menerima instruksi."

        return result

    async def prompt(self, text):
        if not self.session_id:
            raise RuntimeError("Session belum dibuat")

        self.activity = "Menganalisis instruksi..."

        try:
            print("[ACP PROMPT] Mengirim instruksi ke agent...")

            result = await self.request(
                "session/prompt",
                {
                    "sessionId": self.session_id,
                    "prompt": [
                        {
                            "type": "text",
                            "text": text
                        }
                    ]
                },
                timeout=600
            )

            print(
                "[ACP PROMPT RESULT]",
                repr(result)[:2000]
            )

            self.activity = "Menyelesaikan pekerjaan..."

            print(
                "[ACP PROMPT] Agent menyelesaikan instruksi."
            )

            return result

        except Exception as error:
            self.activity = "Terjadi kesalahan."

            print(
                "[ACP PROMPT ERROR]",
                repr(error)
            )

            raise

    async def set_model(self, model_id):
        if not self.session_id:
            raise RuntimeError("Session belum dibuat")

        return await self.request(
            "session/set_model",
            {
                "sessionId": self.session_id,
                "modelId": model_id
            }
        )

    async def close(self):
        for task in list(self.request_tasks):
            task.cancel()

        self._fail_pending_requests(
            "ACP client dihentikan."
        )

        if self.process:
            if self.process.returncode is None:
                self.process.terminate()

                try:
                    await asyncio.wait_for(
                        self.process.wait(),
                        timeout=5
                    )

                except asyncio.TimeoutError:
                    self.process.kill()
                    await self.process.wait()

            if self.reader_task:
                self.reader_task.cancel()

                try:
                    await self.reader_task

                except asyncio.CancelledError:
                    pass

        self.process = None
        self.reader_task = None
        self.session_id = None
        self.initialized = False
        self.activity = "Agent dihentikan."
