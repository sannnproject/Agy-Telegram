import json
import subprocess
import shutil
import os
from pathlib import Path

agy = shutil.which("agy")

if not agy:
    raise RuntimeError("Antigravity CLI tidak ditemukan")

print(f"AGY executable: {agy}")

process = subprocess.Popen(
    [agy, "acp"],
    cwd=os.getcwd(),
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=None,
    text=True,
    bufsize=1
)

request_id = 0


def send_request(method, params):
    global request_id

    request_id += 1

    payload = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": method,
        "params": params
    }

    process.stdin.write(json.dumps(payload) + "\n")
    process.stdin.flush()

    while True:
        line = process.stdout.readline()

        if not line:
            raise RuntimeError("ACP connection closed")

        message = json.loads(line)

        if message.get("id") == request_id:
            if "error" in message:
                raise RuntimeError(message["error"])

            return message.get("result", {})


try:
    print("\n[1] Initializing ACP...")

    result = send_request(
        "initialize",
        {
            "protocolVersion": 1,
            "clientCapabilities": {},
            "clientInfo": {
                "name": "sann404-agent",
                "title": "SANN404 AGENT",
                "version": "0.1.0"
            }
        }
    )

    print("ACP initialized successfully")

    print("\n[2] Creating session...")

    session = send_request(
        "session/new",
        {
            "cwd": str(Path.cwd()),
            "mcpServers": []
        }
    )

    print("Session ID:", session.get("sessionId"))

    models = (
        session.get("models", {})
        .get("availableModels", [])
    )

    print("\n[3] Available models:")

    for model in models:
        print(
            "-",
            model.get("name"),
            "|",
            model.get("modelId")
        )

    print("\nACP CONNECTION SUCCESSFUL")

finally:
    process.terminate()
    process.wait(timeout=5)
