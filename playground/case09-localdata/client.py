"""Client for sending JSON requests to dify plugin."""

import json
import subprocess
import sys
from typing import Any, Mapping


def send_request(process: subprocess.Popen, request: Mapping[str, Any]) -> None:
    """Send a JSON request to the plugin process."""
    request_json = json.dumps(request) + "\n"
    if process.stdin:
        process.stdin.write(request_json)
        process.stdin.flush()
    print(f"SENT: {request_json.strip()}", file=sys.stderr)


def read_responses(process: subprocess.Popen, count: int = 5) -> list[str]:
    """Read responses from the plugin process."""
    responses: list[str] = []
    if process.stdout:
        for _ in range(count):
            try:
                line = process.stdout.readline()
                if line:
                    responses.append(line.strip())
                    print(f"RECV: {line.strip()}", file=sys.stderr)
            except Exception:
                break
    return responses


# Test requests for case09
INVOKE_TOOL_REQUEST = {
    "invoke_id": "mock-001",
    "type": "tool",
    "action": "invoke_tool",
    "request": {
        "tool_name": "fetch_data",
        "item_id": "item-123",
        "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5109"},
    },
}

if __name__ == "__main__":
    print("case09 test requests:")
    print(json.dumps(INVOKE_TOOL_REQUEST, indent=2))
