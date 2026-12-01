import asyncio
from core.session_manager import SessionManager


async def main():
    manager = SessionManager()

    try:
        print("[1] Creating agent...")

        agent = await manager.create_agent("6392196758")

        print("[OK] Agent created")
        print(agent)

        print("\n[2] Checking workspace...")

        client = manager.get_agent("6392196758")

        print("ACP Client:", client is not None)
        print("Workspace:", agent["workspace"])

        print("\n[3] Listing agents...")

        for item in manager.list_agents():
            print(item)

        print("\n[OK] SESSION MANAGER TEST SUCCESSFUL")

    except Exception as error:
        print("[ERROR]", repr(error))

    finally:
        await manager.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
