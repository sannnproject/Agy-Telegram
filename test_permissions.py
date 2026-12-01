import asyncio
from core.permission_manager import PermissionManager


async def main():
    manager = PermissionManager(timeout=10)

    params = {
        "sessionId": "test-session",
        "toolCall": {
            "title": "Run terminal command"
        },
        "options": [
            {
                "optionId": "allow-once",
                "name": "Allow once"
            },
            {
                "optionId": "reject",
                "name": "Reject"
            }
        ]
    }

    async def simulate_request():
        return await manager.request_permission(
            "6392196758",
            params
        )

    task = asyncio.create_task(simulate_request())

    await asyncio.sleep(0.2)

    pending = await manager.get_pending("6392196758")

    print("[1] Pending permissions:")
    print(pending)

    request_id = pending[0]["request_id"]

    print("\n[2] Approving permission...")

    result = await manager.approve(
        "6392196758",
        request_id,
        "allow-once"
    )

    print("Approved:", result)

    response = await task

    print("\n[3] ACP permission response:")
    print(response)

    print("\n[OK] PERMISSION MANAGER TEST SUCCESSFUL")


if __name__ == "__main__":
    asyncio.run(main())
