"""Test client for case05-trigger plugin."""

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
    """Run test sequences for trigger plugin."""
    # Subscribe request
    subscribe_req = {
        "invoke_id": "trigger-001",
        "type": "trigger",
        "action": "subscribe_trigger",
        "request": {
            "parameters": {"event": "ping"},
            "credentials": {"token": "demo", "base_url": "http://127.0.0.1:5105"},
        },
    }

    # Invoke event request
    event_req = {
        "invoke_id": "trigger-002",
        "type": "trigger",
        "action": "invoke_trigger_event",
        "request": {
            "event": "ping",
            "payload": {"msg": "hello"},
            "credentials": {"token": "demo", "base_url": "http://127.0.0.1:5105"},
        },
    }

    print("Test requests for case05-trigger:")
    print("\n1. Subscribe trigger:")
    print(json.dumps(subscribe_req, indent=2))
    print("\n2. Invoke trigger event:")
    print(json.dumps(event_req, indent=2))


if __name__ == "__main__":
    main()
