"""JSON protocol client for testing OAuth plugin via stdin/stdout."""

import json
import subprocess
import sys
import time
from pathlib import Path


def send_request(proc: subprocess.Popen, request: dict) -> list[dict]:
    """Send a request and collect all responses until plugin_invoke_end."""
    line = json.dumps(request) + "\n"
    proc.stdin.write(line)
    proc.stdin.flush()

    responses = []
    while True:
        resp_line = proc.stdout.readline()
        if not resp_line:
            break
        try:
            resp = json.loads(resp_line.strip())
            responses.append(resp)
            if resp.get("type") == "plugin_invoke_end":
                break
            if resp.get("type") == "error":
                break
        except json.JSONDecodeError:
            continue
    return responses


def wait_ready(proc: subprocess.Popen, timeout: float = 30.0) -> bool:
    """Wait for plugin_ready message."""
    start = time.time()
    while time.time() - start < timeout:
        line = proc.stdout.readline()
        if not line:
            time.sleep(0.1)
            continue
        try:
            msg = json.loads(line.strip())
            print(f"[STARTUP] {msg}", flush=True)
            if msg.get("type") == "plugin_ready":
                return True
            if msg.get("type") == "error":
                print(f"[ERROR] {msg}", flush=True)
                return False
        except json.JSONDecodeError:
            continue
    return False


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: uv run python client.py <plugin.difypkg>")
        sys.exit(1)

    pkg_path = Path(sys.argv[1])
    if not pkg_path.exists():
        print(f"Package not found: {pkg_path}")
        sys.exit(1)

    trace_dir = Path(__file__).parent / "trace"
    trace_dir.mkdir(exist_ok=True)
    trace_file = trace_dir / "e2e_trace.json"

    print(f"Starting plugin: {pkg_path}", flush=True)
    proc = subprocess.Popen(
        ["dify", "plugin", "run", str(pkg_path), "-m", "stdio", "-r", "json"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
    )

    traces = []
    try:
        if not wait_ready(proc):
            print("Plugin failed to start")
            sys.exit(1)

        # Test 1: get_credentials (exchange code for token)
        req1 = {
            "invoke_id": "oauth-001",
            "type": "oauth",
            "action": "get_credentials",
            "request": {
                "provider": "mock_oauth",
                "redirect_uri": "http://localhost/callback",
                "credentials": {
                    "client_id": "foo",
                    "client_secret": "bar",
                    "base_url": "http://127.0.0.1:5108",
                },
                "code": "fake-code",
            },
        }
        print(f"\n[REQUEST] {json.dumps(req1)}", flush=True)
        resp1 = send_request(proc, req1)
        for r in resp1:
            print(f"[RESPONSE] {json.dumps(r)}", flush=True)
        traces.append({"request": req1, "responses": resp1})

        # Test 2: refresh_credentials
        req2 = {
            "invoke_id": "oauth-002",
            "type": "oauth",
            "action": "refresh_credentials",
            "request": {
                "provider": "mock_oauth",
                "redirect_uri": "http://localhost/callback",
                "credentials": {
                    "client_id": "foo",
                    "client_secret": "bar",
                    "base_url": "http://127.0.0.1:5108",
                },
                "refresh_token": "fake-refresh-token",
            },
        }
        print(f"\n[REQUEST] {json.dumps(req2)}", flush=True)
        resp2 = send_request(proc, req2)
        for r in resp2:
            print(f"[RESPONSE] {json.dumps(r)}", flush=True)
        traces.append({"request": req2, "responses": resp2})

    finally:
        proc.terminate()
        proc.wait(timeout=5)

    # Save traces
    with open(trace_file, "w") as f:
        json.dump(traces, f, indent=2)
    print(f"\n[TRACE] Saved to {trace_file}", flush=True)


if __name__ == "__main__":
    main()
