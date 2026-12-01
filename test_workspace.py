from core.workspace_manager import WorkspaceManager

manager = WorkspaceManager()

USER_ID = "6392196758"

print("[1] Creating directory...")
manager.create_directory(USER_ID, "src")

print("[2] Writing file...")
manager.write_file(
    USER_ID,
    "src/hello.py",
    'print("Hello from SANN404 AGENT")'
)

print("[3] Reading file...")
content = manager.read_file(USER_ID, "src/hello.py")
print(content)

print("\n[4] Listing workspace...")
for item in manager.list_files(USER_ID):
    print(item)

print("\n[5] Testing security...")
try:
    manager.read_file(USER_ID, "../../config.json")
except PermissionError:
    print("[OK] Access outside workspace blocked")

print("\n[OK] WORKSPACE MANAGER TEST SUCCESSFUL")
