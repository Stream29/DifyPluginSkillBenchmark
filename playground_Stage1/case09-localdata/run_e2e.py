#!/usr/bin/env python3
"""E2E test runner for case09-localdata plugin."""

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Mapping


SCRIPT_DIR = Path(__file__).parent
TRACE_DIR = SCRIPT_DIR / "trace"
TRACE_DIR.mkdir(exist_ok=True)


def log(msg: str) -> None:
    """Log message to stdout and trace file."""
    print(msg, flush=True)
    with open(TRACE_DIR / "test.log", "a") as f:
        f.write(msg + "\n")


def start_mock_server() -> subprocess.Popen:
    """Start the mock server."""
    log("Starting mock server on port 5109...")
    proc = subprocess.Popen(
        ["uv", "run", "python", str(SCRIPT_DIR / "mock_server.py")],
        stdout=open(TRACE_DIR / "mock_server.log", "w"),
        stderr=subprocess.STDOUT,
    )
    time.sleep(1)
    return proc


def start_plugin() -> subprocess.Popen:
    """Start the dify plugin."""
    log("Starting plugin...")
    proc = subprocess.Popen(
        [
            "dify",
            "plugin",
            "run",
            str(SCRIPT_DIR / "case09-localdata.difypkg"),
            "-m",
            "stdio",
            "-r",
            "json",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
    )
    return proc


def read_until_ready(proc: subprocess.Popen, timeout: float = 10.0) -> list[str]:
    """Read from plugin stdout until ready or timeout."""
    responses: list[str] = []
    start = time.time()

    while time.time() - start < timeout:
        if proc.stdout is None:
            break
        try:
            line = proc.stdout.readline()
            if line:
                responses.append(line.strip())
                log(f"PLUGIN_OUT: {line.strip()}")
                if '"type":"plugin_ready"' in line or '"type": "plugin_ready"' in line:
                    log("Plugin is ready!")
                    break
        except Exception as e:
            log(f"Read error: {e}")
            break

    return responses


def send_request(proc: subprocess.Popen, request: Mapping[str, Any]) -> list[str]:
    """Send a request and read responses."""
    request_json = json.dumps(request)
    log(f"SENDING: {request_json}")

    # Save request to trace
    with open(TRACE_DIR / "request.json", "w") as f:
        json.dump(request, f, indent=2)

    if proc.stdin:
        proc.stdin.write(request_json + "\n")
        proc.stdin.flush()

    # Read responses
    responses: list[str] = []
    start = time.time()
    timeout = 5.0

    while time.time() - start < timeout:
        if proc.stdout is None:
            break
        try:
            line = proc.stdout.readline()
            if line:
                responses.append(line.strip())
                log(f"RESPONSE: {line.strip()}")
                if (
                    '"type":"plugin_invoke_end"' in line
                    or '"type": "plugin_invoke_end"' in line
                ):
                    break
        except Exception:
            break

    return responses


def main() -> int:
    """Run the E2E test."""
    # Clear log
    with open(TRACE_DIR / "test.log", "w") as f:
        f.write(f"=== Case09 Local Data E2E Test ===\n")
        f.write(f"Timestamp: {time.strftime('%Y-%m-%dT%H:%M:%S')}\n\n")

    mock_proc = None
    plugin_proc = None

    try:
        # Start mock server
        mock_proc = start_mock_server()

        # Start plugin
        plugin_proc = start_plugin()

        # Wait for plugin ready
        log("Waiting for plugin ready...")
        read_until_ready(plugin_proc)

        # Send invoke_tool request
        request = {
            "invoke_id": "mock-001",
            "type": "tool",
            "action": "invoke_tool",
            "request": {
                "tool_name": "fetch_data",
                "item_id": "item-123",
                "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5109"},
            },
        }

        log("\n=== Sending invoke_tool request ===")
        responses = send_request(plugin_proc, request)

        # Save responses
        with open(TRACE_DIR / "responses.json", "w") as f:
            json.dump(responses, f, indent=2)

        # Wait a bit for mock to log
        time.sleep(1)

        # Show mock server log
        log("\n=== Mock Server Log ===")
        mock_log = TRACE_DIR / "mock_server.log"
        if mock_log.exists():
            content = mock_log.read_text()
            log(content)
            # Check if mock received the request
            if "MOCK_RECEIVED" in content and "/local/data" in content:
                log("\n✅ SUCCESS: Mock server received request to /local/data")
                return 0
            else:
                log("\n❌ FAILED: Mock server did not receive expected request")
                return 1
        else:
            log("No mock log found")
            return 1

    finally:
        log("\nCleaning up...")
        if plugin_proc:
            plugin_proc.terminate()
            try:
                plugin_proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                plugin_proc.kill()
        if mock_proc:
            mock_proc.terminate()
            try:
                mock_proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                mock_proc.kill()


if __name__ == "__main__":
    sys.exit(main())
