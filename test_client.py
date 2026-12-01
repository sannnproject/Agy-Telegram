import asyncio
from core.acp_client import ACPClient


async def main():
    client = ACPClient()

    def handle_update(method, params):
        print("\n[ACP UPDATE]")
        print("Method:", method)
        print("Data:", params)

    client.on_update = handle_update

    try:
        print("[1] Starting ACP...")
        await client.start()
        print("[OK] ACP initialized")

        print("\n[2] Creating session...")
        session = await client.create_session()
        print("[OK] Session:", client.session_id)

        print("\n[3] Sending prompt...")
        response = await client.prompt(
            "Balas singkat: SANN404 AGENT CONNECTED SUCCESSFULLY. "
            "Jangan menjalankan perintah atau mengubah file."
        )

        print("\n[4] Prompt completed:")
        print(response)

    except Exception as error:
        print("\n[ERROR]", repr(error))

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
