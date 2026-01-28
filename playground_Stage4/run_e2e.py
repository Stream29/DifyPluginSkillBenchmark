#!/usr/bin/env python3
"""Generic E2E runner for playground cases."""

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


def read_startup(
    proc: subprocess.Popen[str], log_file: Path, timeout: float = 60.0
) -> bool:
    """Read startup lines until plugin_ready or timeout."""
    start = time.time()
    while time.time() - start < timeout:
        if proc.stdout is None:
            break
        line = proc.stdout.readline()
        if not line:
            time.sleep(0.1)
            continue
        with log_file.open("a") as log:
            log.write(f"PLUGIN_STARTUP: {line.strip()}\n")
        if "plugin_ready" in line:
            return True
        if '"type":"error"' in line:
            return False
    with log_file.open("a") as log:
        log.write("PLUGIN_ERROR: plugin_ready timeout\n")
    return False


def send_request(
    proc: subprocess.Popen[str], request: dict[str, Any], log_file: Path
) -> list[dict[str, Any]]:
    """Send request and collect responses for invoke_id."""
    responses: list[dict[str, Any]] = []
    if proc.stdin is None or proc.stdout is None:
        return responses

    invoke_id = request.get("invoke_id")
    try:
        proc.stdin.write(json.dumps(request) + "\n")
        proc.stdin.flush()
    except BrokenPipeError:
        with log_file.open("a") as log:
            log.write("PLUGIN_ERROR: BrokenPipeError while sending request\n")
        return responses

    start = time.time()
    timeout = 5.0
    while time.time() - start < timeout:
        line = proc.stdout.readline()
        if not line:
            time.sleep(0.1)
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            with log_file.open("a") as log:
                log.write(f"PLUGIN_RAW: {line.strip()}\n")
            continue
        with log_file.open("a") as log:
            log.write(f"PLUGIN_OUT: {line.strip()}\n")
        if invoke_id and msg.get("invoke_id") != invoke_id:
            continue
        responses.append(msg)
        if msg.get("type") in {"plugin_invoke_end", "error"}:
            break
    if time.time() - start >= timeout:
        with log_file.open("a") as log:
            log.write("PLUGIN_ERROR: timeout waiting for response\n")
    return responses


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: uv run --no-project python run_e2e.py <case_dir>")
        return 1

    case_dir = Path(sys.argv[1]).resolve()
    trace_dir = case_dir / "trace"
    trace_dir.mkdir(exist_ok=True)

    log_file = trace_dir / "run.log"
    log_file.write_text("=== E2E RUN ===\n")

    requests_path = trace_dir / "requests.json"
    if not requests_path.exists():
        with log_file.open("a") as log:
            log.write("Missing trace/requests.json\n")
        print("Missing trace/requests.json")
        return 1

    requests: list[dict[str, Any]] = json.loads(requests_path.read_text())

    pkg_files = list(case_dir.glob("*.difypkg"))
    if not pkg_files:
        with log_file.open("a") as log:
            log.write("Missing .difypkg\n")
        print("Missing .difypkg")
        return 1
    pkg_path = pkg_files[0]

    commands = [
        f"uv run --no-project python {case_dir / 'mock_server.py'}",
        f"dify plugin run {pkg_path} -m stdio -r json -l",
        f"uv run --no-project python {Path(__file__).name} {case_dir}",
    ]
    (trace_dir / "commands.txt").write_text("\n".join(commands))

    mock_log = trace_dir / "mock_server.log"
    mock_proc = subprocess.Popen(
        ["uv", "run", "--no-project", "python", str(case_dir / "mock_server.py")],
        cwd=case_dir,
        stdout=mock_log.open("w"),
        stderr=subprocess.STDOUT,
    )
    time.sleep(1)

    plugin_proc = subprocess.Popen(
        [
            "dify",
            "plugin",
            "run",
            str(pkg_path),
            "-m",
            "stdio",
            "-r",
            "json",
            "-l",
        ],
        cwd=case_dir,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    try:
        ready = read_startup(plugin_proc, log_file)
        responses: list[dict[str, Any]] = []
        if ready:
            for request in requests:
                responses.append(
                    {
                        "request": request,
                        "responses": send_request(plugin_proc, request, log_file),
                    }
                )
        else:
            with log_file.open("a") as log:
                log.write("PLUGIN_ERROR: plugin_ready not received; skip requests\n")
        (trace_dir / "response.json").write_text(json.dumps(responses, indent=2))
        (trace_dir / "request.json").write_text(json.dumps(requests, indent=2))
    finally:
        plugin_proc.terminate()
        try:
            plugin_proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            plugin_proc.kill()
        mock_proc.terminate()
        try:
            mock_proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            mock_proc.kill()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
