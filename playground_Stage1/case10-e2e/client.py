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


# Test requests for case10
VALIDATE_CREDENTIALS_REQUEST = {
    "invoke_id": "e2e-001",
    "type": "tool",
    "action": "validate_tool_credentials",
    "request": {
        "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5110"}
    },
}

INVOKE_TOOL_REQUEST = {
    "invoke_id": "e2e-002",
    "type": "tool",
    "action": "invoke_tool",
    "request": {
        "tool_name": "echo_request",
        "params": {"text": "hello"},
        "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5110"},
    },
}

if __name__ == "__main__":
    print("case10 test requests:")
    print("1. Validate credentials:")
    print(json.dumps(VALIDATE_CREDENTIALS_REQUEST, indent=2))
    print("\n2. Invoke tool:")
    print(json.dumps(INVOKE_TOOL_REQUEST, indent=2))
