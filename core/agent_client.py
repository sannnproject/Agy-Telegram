import asyncio
import json
import os
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class AgentClient:
    def __init__(
        self,
        workspace,
        core_binary=None,
        agy_path=None,
        timeout_seconds=900,
    ):
        self.workspace = Path(workspace).expanduser().resolve()

        binary = (
            core_binary
            or os.getenv("SANN404_CORE")
            or str(BASE_DIR / "bin" / "sann404-agent-core")
        )

        self.core_binary = Path(binary).expanduser().resolve()

        configured_agy = agy_path or os.getenv("AGY_BIN", "agy")
        self.agy_path = shutil.which(configured_agy) or configured_agy

        self.timeout_seconds = timeout_seconds
        self.session_id = None
        self.on_update = None
        self.activity = "Menunggu instruksi..."
        self.activity_log = []

        self._lock = asyncio.Lock()
        self._stopped = False
        self._process = None

    async def start(self):
        if not self.core_binary.is_file():
            raise FileNotFoundError(
                f"Rust Core tidak ditemukan: {self.core_binary}"
            )

        if not os.access(self.core_binary, os.X_OK):
            raise PermissionError(
                f"Rust Core tidak memiliki izin eksekusi: {self.core_binary}"
            )

        if not self.workspace.is_dir():
            raise FileNotFoundError(
                f"Workspace tidak ditemukan: {self.workspace}"
            )

        self._stopped = False
        return True

    async def create_session(self):
        return {
            "conversation_id": self.session_id,
            "models": {"currentModelId": None},
        }

    @staticmethod
    def _stringify(value, limit=1800):
        if value is None:
            return ""

        if isinstance(value, str):
            result = value
        else:
            try:
                result = json.dumps(
                    value,
                    ensure_ascii=False,
                    indent=2,
                )
            except (TypeError, ValueError):
                result = str(value)

        if len(result) > limit:
            result = result[:limit] + "\n... (dipotong)"

        return result

    @staticmethod
    def _tool_detail(parameters):
        if not isinstance(parameters, dict):
            return ""

        preferred_keys = (
            "CommandLine",
            "command",
            "command_line",
            "AbsolutePath",
            "file_path",
            "path",
            "directory",
            "url",
            "query",
        )

        details = []

        for key in preferred_keys:
            value = parameters.get(key)
            if value is not None and str(value).strip():
                details.append(f"{key}: {value}")

        if not details:
            for key, value in list(parameters.items())[:4]:
                details.append(f"{key}: {AgentClient._stringify(value, 300)}")

        return "\n".join(details)[:1200]

    async def _emit_update(self, event, data):
        if not self.on_update:
            return

        try:
            await self.on_update(
                "session/update",
                {
                    "sessionId": self.session_id,
                    "update": data,
                },
            )
        except Exception as error:
            print("[AGENT UPDATE ERROR]", repr(error))

    async def _emit_activity(self, activity):
        self.activity_log.append(activity)
        self.activity_log = self.activity_log[-12:]

        await self._emit_update(
            None,
            {
                "sessionUpdate": "agent_activity",
                "activity": activity,
            },
        )

    async def _handle_tool_step(self, data):
        state = str(data.get("state") or "").upper()
        step_index = data.get("step_index")

        tool_info = data.get("tool_info") or {}
        if not isinstance(tool_info, dict):
            tool_info = {}

        tool_name = (
            data.get("tool_name")
            or tool_info.get("name")
            or "Antigravity Tool"
        )

        parameters = tool_info.get("parameters") or {}
        detail = self._tool_detail(parameters)

        if not detail:
            detail = self._stringify(parameters, 900)

        output = self._stringify(tool_info.get("output"), 1400)
        error = tool_info.get("error")

        if isinstance(error, dict):
            error_text = (
                error.get("message")
                or self._stringify(error)
            )
        else:
            error_text = self._stringify(error, 1200)

        existing = None

        if step_index is not None:
            for item in reversed(self.activity_log):
                if item.get("step_index") == step_index:
                    existing = item
                    break

        if existing is None and state == "DONE":
            for item in reversed(self.activity_log):
                if (
                    item.get("tool") == tool_name
                    and item.get("status") == "running"
                ):
                    existing = item
                    break

        if existing is None:
            existing = {
                "kind": "tool",
                "tool": str(tool_name),
                "title": f"Menjalankan {tool_name}",
                "detail": detail,
                "output": "",
                "error": "",
                "status": "running",
                "step_index": step_index,
            }
            self.activity_log.append(existing)

        if detail:
            existing["detail"] = detail

        if output:
            existing["output"] = output

        if error_text:
            existing["error"] = error_text

        if state == "DONE":
            existing["status"] = (
                "failed" if error_text else "completed"
            )
            self.activity = (
                f"Tool gagal: {tool_name}"
                if error_text
                else f"Selesai: {tool_name}"
            )
        else:
            existing["status"] = "running"
            self.activity = f"Menjalankan: {tool_name}"

        self.activity_log = self.activity_log[-12:]

        await self._emit_update(
            None,
            {
                "sessionUpdate": "agent_activity",
                "activity": dict(existing),
            },
        )

    async def _handle_event(self, event):
        event_type = event.get("event")

        if event_type == "init":
            conversation_id = event.get("conversation_id")

            if conversation_id:
                self.session_id = conversation_id

            self.activity = "Agent memulai pekerjaan..."
            return None

        if event_type == "step_update":
            data = event.get("data") or {}

            conversation_id = data.get("conversation_id")
            if conversation_id:
                self.session_id = conversation_id

            step_type = data.get("step_type")
            state = data.get("state")
            text_delta = data.get("text_delta", "")

            if step_type == "agent_response":
                self.activity = "Menyusun respons..."

                if text_delta:
                    await self._emit_update(
                        event,
                        {
                            "sessionUpdate": "agent_message_chunk",
                            "content": {
                                "type": "text",
                                "text": text_delta,
                            },
                        },
                    )

            elif step_type == "tool":
                await self._handle_tool_step(data)

            elif step_type == "checkpoint":
                self.activity = "Mengevaluasi hasil pekerjaan..."

                await self._emit_activity({
                    "kind": "checkpoint",
                    "title": "Evaluasi pekerjaan",
                    "detail": "",
                    "output": "",
                    "error": "",
                    "status": str(state or "running").lower(),
                    "step_index": data.get("step_index"),
                })

            elif step_type == "user_input":
                self.activity = "Memproses instruksi..."

            elif step_type:
                self.activity = f"Memproses: {step_type}"

            if state == "DONE" and step_type != "agent_response":
                if step_type != "tool":
                    self.activity = "Memproses hasil pekerjaan..."

            return None

        if event_type == "result":
            result = event.get("result") or {}

            conversation_id = result.get("conversation_id")
            if conversation_id:
                self.session_id = conversation_id

            if result.get("status") != "SUCCESS":
                raise RuntimeError(
                    result.get("response")
                    or "Antigravity gagal menyelesaikan prompt."
                )

            self.activity = "Pekerjaan selesai."
            return result.get("response", "")

        if event_type == "error":
            raise RuntimeError(
                event.get("error", "Kesalahan pada Rust Agent Core.")
            )

        return None

    async def prompt(self, prompt):
        if self._stopped:
            raise RuntimeError("Agent sudah dihentikan.")

        if not prompt or not prompt.strip():
            raise ValueError("Prompt tidak boleh kosong.")

        async with self._lock:
            self.activity_log = []

            request = {
                "prompt": prompt,
                "workspace": str(self.workspace),
                "conversation_id": self.session_id,
                "agy_path": self.agy_path,
                "timeout_seconds": self.timeout_seconds,
            }

            self.activity = "Menghubungkan ke Antigravity Headless..."

            self._process = await asyncio.create_subprocess_exec(
                str(self.core_binary),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(BASE_DIR),
            )

            async def read_stderr():
                output = []

                while True:
                    line = await self._process.stderr.readline()
                    if not line:
                        break

                    output.append(line.decode(errors="replace"))

                return "".join(output)

            stderr_task = asyncio.create_task(read_stderr())

            async def communicate():
                self._process.stdin.write(
                    json.dumps(request).encode()
                )
                await self._process.stdin.drain()
                self._process.stdin.close()

                final_response = None

                while True:
                    line = await self._process.stdout.readline()

                    if not line:
                        break

                    decoded = line.decode(errors="replace").strip()
                    if not decoded:
                        continue

                    try:
                        event = json.loads(decoded)
                    except json.JSONDecodeError:
                        print("[RUST INVALID EVENT]", decoded[:500])
                        continue

                    response = await self._handle_event(event)

                    if response is not None:
                        final_response = response

                return final_response

            try:
                response = await asyncio.wait_for(
                    communicate(),
                    timeout=self.timeout_seconds + 30,
                )

                return_code = await self._process.wait()
                stderr_output = await stderr_task

                if return_code != 0:
                    raise RuntimeError(
                        stderr_output.strip()
                        or (
                            "Rust Core berhenti dengan exit code "
                            f"{return_code}."
                        )
                    )

                if response is None:
                    raise RuntimeError(
                        "Antigravity selesai tanpa mengirim result."
                    )

                self.activity = "Pekerjaan selesai."
                return response.strip()

            except asyncio.TimeoutError:
                if self._process and self._process.returncode is None:
                    self._process.kill()
                    await self._process.wait()

                await stderr_task

                raise TimeoutError(
                    "Waktu pemrosesan Antigravity telah habis."
                )

            except asyncio.CancelledError:
                if self._process and self._process.returncode is None:
                    self._process.kill()
                    await self._process.wait()

                if not stderr_task.done():
                    await stderr_task

                raise

            finally:
                self._process = None

    async def close(self):
        self._stopped = True

        if self._process and self._process.returncode is None:
            self._process.kill()
            await self._process.wait()

    async def aclose(self):
        await self.close()
