import json
import subprocess
import shutil
from pathlib import Path

agy = shutil.which("agy")

if not agy:
    raise RuntimeError("AGY tidak ditemukan")

process = subprocess.Popen(
    [agy, "acp"],
    cwd=str(Path.cwd()),
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=None,
    text=True,
    bufsize=1
)

request_id = 0


def request(method, params):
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

        data = json.loads(line)

        if data.get("id") == request_id:
            if "error" in data:
                raise RuntimeError(data["error"])

            return data.get("result", {})


try:
    print("Initializing ACP...")

    initialize = request(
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

    print("Creating session...")

    session = request(
        "session/new",
        {
            "cwd": str(Path.cwd()),
            "mcpServers": []
        }
    )

    result = {
        "initialize": initialize,
        "session": session
    }

    output = Path("storage/acp_capabilities.json")

    output.parent.mkdir(exist_ok=True)

    output.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    print("\n=== ACP CAPABILITIES ===")

    print(json.dumps(
        initialize,
        indent=2
    ))

    print("\n=== SESSION CONFIGURATION ===")

    print(json.dumps(
        session,
        indent=2
    ))

    print("\nDiagnostic saved:", output)

finally:
    process.terminate()
    process.wait(timeout=5)
