import asyncio
import uuid


class PermissionManager:
    def __init__(self, timeout=300):
        self.timeout = timeout
        self.pending = {}
        self.lock = asyncio.Lock()

    async def request_permission(self, user_id, params, on_request=None):
        request_id = str(uuid.uuid4())

        options = params.get("options", [])

        loop = asyncio.get_running_loop()
        future = loop.create_future()

        request = {
            "request_id": request_id,
            "user_id": str(user_id),
            "session_id": params.get("sessionId"),
            "tool_call": params.get("toolCall", {}),
            "options": options,
            "future": future,
        }

        async with self.lock:
            self.pending[request_id] = request

        try:
            if on_request:
                await on_request({
                    "request_id": request_id,
                    "user_id": str(user_id),
                    "session_id": request["session_id"],
                    "tool_call": request["tool_call"],
                    "options": options,
                })

            return await asyncio.wait_for(
                future,
                timeout=self.timeout
            )

        except asyncio.TimeoutError:
            return {"outcome": "cancelled"}

        finally:
            async with self.lock:
                self.pending.pop(request_id, None)

    async def get_pending(self, user_id):
        async with self.lock:
            return [
                {
                    "request_id": item["request_id"],
                    "session_id": item["session_id"],
                    "tool_call": item["tool_call"],
                    "options": item["options"],
                }
                for item in self.pending.values()
                if item["user_id"] == str(user_id)
            ]

    async def approve(self, user_id, request_id, option_id):
        async with self.lock:
            request = self.pending.get(request_id)

            if not request:
                return False

            if request["user_id"] != str(user_id):
                return False

            valid_options = [
                option.get("optionId")
                for option in request["options"]
            ]

            if option_id not in valid_options:
                return False

            if request["future"].done():
                return False

            request["future"].set_result({
                "outcome": "selected",
                "optionId": option_id,
            })

            return True

    async def reject(self, user_id, request_id):
        async with self.lock:
            request = self.pending.get(request_id)

            if not request:
                return False

            if request["user_id"] != str(user_id):
                return False

            if request["future"].done():
                return False

            request["future"].set_result({
                "outcome": "cancelled"
            })

            return True
