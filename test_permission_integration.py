import asyncio

from core.acp_client import ACPClient
from core.permission_manager import PermissionManager


async def main():
    manager = PermissionManager(timeout=60)

    async def handle_permission(params):
        print("\n[PERMISSION REQUEST]")
        print(params)

        print("\nPermintaan izin diterima.")
        print("Untuk pengujian, semua permintaan dibatalkan.")

        return {"outcome": "cancelled"}

    client = ACPClient(
        permission_handler=handle_permission
    )

    try:
        print("[1] Starting ACP...")
        await client.start()

        print("[2] Creating session...")
        session = await client.create_session()

        print("[OK] Session:", client.session_id)

        print("\n[3] Permission handler:")
        print(client.permission_handler is not None)

        print("\n[OK] INTEGRATION INITIALIZED")

    except Exception as error:
        print("[ERROR]", repr(error))

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
