"""Test client for case06-extension plugin."""

import json
import subprocess
import sys
from typing import Any


def send_json(proc: subprocess.Popen, request: dict[str, Any]) -> list[dict[str, Any]]:
    """Send JSON request and collect responses until plugin_invoke_end."""
    assert proc.stdin and proc.stdout
    line = json.dumps(request) + "\n"
    proc.stdin.write(line)
    proc.stdin.flush()

    responses: list[dict[str, Any]] = []
    while True:
        resp_line = proc.stdout.readline()
        if not resp_line:
            break
        try:
            resp = json.loads(resp_line)
            responses.append(resp)
            if resp.get("type") == "plugin_invoke_end":
                break
        except json.JSONDecodeError:
            continue
    return responses


def main() -> None:
    """Run test sequences for extension plugin."""
    # Invoke endpoint request
    endpoint_req = {
        "invoke_id": "endpoint-001",
        "type": "endpoint",
        "action": "invoke_endpoint",
        "request": {
            "path": "/proxy",
            "method": "POST",
            "body": {"text": "hello"},
        },
    }

    print("Test requests for case06-extension:")
    print("\n1. Invoke endpoint /proxy:")
    print(json.dumps(endpoint_req, indent=2))


if __name__ == "__main__":
    main()
