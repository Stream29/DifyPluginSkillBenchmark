#!/usr/bin/env python3
"""E2E test runner for case10-e2e plugin."""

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
    log("Starting mock server on port 5110...")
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
            str(SCRIPT_DIR / "case10-e2e.difypkg"),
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


def send_request(
    proc: subprocess.Popen, request: Mapping[str, Any], request_name: str = "request"
) -> list[str]:
    """Send a request and read responses."""
    request_json = json.dumps(request)
    log(f"SENDING ({request_name}): {request_json}")

    # Save request to trace
    with open(TRACE_DIR / f"{request_name}.json", "w") as f:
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
        f.write(f"=== Case10 E2E Full Chain Test ===\n")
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

        all_responses: list[str] = []

        # Test 1: validate_tool_credentials
        validate_request = {
            "invoke_id": "e2e-001",
            "type": "tool",
            "action": "validate_tool_credentials",
            "request": {
                "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5110"}
            },
        }

        log("\n=== Test 1: validate_tool_credentials ===")
        responses = send_request(plugin_proc, validate_request, "validate_request")
        all_responses.extend(responses)

        # Wait between requests
        time.sleep(1)

        # Test 2: invoke_tool
        invoke_request = {
            "invoke_id": "e2e-002",
            "type": "tool",
            "action": "invoke_tool",
            "request": {
                "tool_name": "echo_request",
                "params": {"text": "hello"},
                "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5110"},
            },
        }

        log("\n=== Test 2: invoke_tool ===")
        responses = send_request(plugin_proc, invoke_request, "invoke_request")
        all_responses.extend(responses)

        # Save all responses
        with open(TRACE_DIR / "all_responses.json", "w") as f:
            json.dump(all_responses, f, indent=2)

        # Wait for mock to log
        time.sleep(1)

        # Show mock server log
        log("\n=== Mock Server Log ===")
        mock_log = TRACE_DIR / "mock_server.log"
        success = True
        if mock_log.exists():
            content = mock_log.read_text()
            log(content)

            # Check if mock received the requests
            if "MOCK_RECEIVED" in content and "/e2e/echo" in content:
                log("\n✅ SUCCESS: Mock server received request to /e2e/echo")
            else:
                log(
                    "\n❌ FAILED: Mock server did not receive expected /e2e/echo request"
                )
                success = False

            # Check for api_key in body
            if '"api_key"' in content or "'api_key'" in content:
                log("✅ api_key found in request body")
            else:
                log("⚠️ api_key not found in request body")
        else:
            log("No mock log found")
            success = False

        return 0 if success else 1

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
