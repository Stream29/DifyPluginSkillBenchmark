"""Test client for case02-datasource E2E testing."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any


class PluginClient:
    def __init__(self, plugin_path: str):
        self.plugin_path = plugin_path
        self.proc: subprocess.Popen[str] | None = None
        self.invoke_counter = 0

    def __enter__(self) -> "PluginClient":
        self.proc = subprocess.Popen(
            ["dify", "plugin", "run", self.plugin_path, "-m", "stdio", "-r", "json"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self._skip_startup()
        return self

    def __exit__(self, *args: Any) -> None:
        if self.proc:
            self.proc.terminate()
            self.proc.wait(timeout=5)

    def _skip_startup(self) -> None:
        if self.proc and self.proc.stdout:
            # Skip info and plugin_ready messages
            self.proc.stdout.readline()  # info: loading plugin
            self.proc.stdout.readline()  # plugin_ready: plugin loaded

    def invoke(
        self, access_type: str, action: str, request: dict[str, Any]
    ) -> list[dict[str, Any]]:
        if not self.proc or not self.proc.stdin or not self.proc.stdout:
            raise RuntimeError("Plugin not started")

        self.invoke_counter += 1
        invoke_id = f"req-{self.invoke_counter:05d}"

        payload = {
            "invoke_id": invoke_id,
            "type": access_type,
            "action": action,
            "request": request,
        }

        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()

        responses: list[dict[str, Any]] = []
        while True:
            line = self.proc.stdout.readline()
            if not line:
                break
            msg = json.loads(line)

            if msg.get("invoke_id") != invoke_id:
                continue

            msg_type = msg.get("type")

            if msg_type == "plugin_response":
                responses.append(msg["response"])
            elif msg_type == "plugin_invoke_end":
                break
            elif msg_type == "error":
                raise RuntimeError(msg["response"]["error"])

        return responses


def main() -> None:
    trace_dir = Path(__file__).parent / "trace"
    trace_dir.mkdir(exist_ok=True)

    # Find the .difypkg file
    pkg_files = list(Path(__file__).parent.glob("*.difypkg"))
    if not pkg_files:
        print("Error: No .difypkg file found", file=sys.stderr)
        sys.exit(1)
    plugin_path = str(pkg_files[0])

    requests: list[dict[str, Any]] = []
    responses: list[dict[str, Any]] = []
    commands: list[str] = []

    commands.append(f"# Running plugin: {plugin_path}")

    with PluginClient(plugin_path) as client:
        # Test 1: validate_datasource_credentials
        req1 = {
            "datasource_type": "website_crawl",
            "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5102"},
        }
        requests.append(
            {
                "invoke_id": "ds-001",
                "type": "datasource",
                "action": "validate_datasource_credentials",
                "request": req1,
            }
        )
        commands.append(
            "# Request 1: validate_datasource_credentials\n"
            + json.dumps(requests[-1], indent=2)
        )

        print("Sending validate_datasource_credentials...")
        resp1 = client.invoke("datasource", "validate_datasource_credentials", req1)
        responses.append({"invoke_id": "ds-001", "responses": resp1})
        print(f"Response: {resp1}")

        # Test 2: invoke_website_datasource_get_crawl
        req2 = {
            "url": "https://example.com",
            "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5102"},
        }
        requests.append(
            {
                "invoke_id": "ds-002",
                "type": "datasource",
                "action": "invoke_website_datasource_get_crawl",
                "request": req2,
            }
        )
        commands.append(
            "# Request 2: invoke_website_datasource_get_crawl\n"
            + json.dumps(requests[-1], indent=2)
        )

        print("Sending invoke_website_datasource_get_crawl...")
        resp2 = client.invoke("datasource", "invoke_website_datasource_get_crawl", req2)
        responses.append({"invoke_id": "ds-002", "responses": resp2})
        print(f"Response: {resp2}")

    # Save traces
    (trace_dir / "request.json").write_text(json.dumps(requests, indent=2))
    (trace_dir / "response.json").write_text(json.dumps(responses, indent=2))
    (trace_dir / "commands.txt").write_text("\n\n".join(commands))

    print(f"\nTraces saved to {trace_dir}")
    print("Test completed successfully!")


if __name__ == "__main__":
    main()
