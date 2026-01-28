"""Mock server for case02-datasource E2E testing on port 5102."""

import json
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Any


class Handler(BaseHTTPRequestHandler):
    def _send(self, payload: dict[str, Any], status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode())

    def _read_body(self) -> str:
        length = int(self.headers.get("Content-Length", "0"))
        if length:
            return self.rfile.read(length).decode("utf-8")
        return ""

    def do_POST(self) -> None:
        body = self._read_body()
        print(f"MOCK_RECEIVED path={self.path} body={body}", flush=True)
        self._send({"ok": True, "path": self.path, "body": body})

    def do_GET(self) -> None:
        print(f"MOCK_RECEIVED path={self.path}", flush=True)
        self._send({"ok": True, "path": self.path})

    def log_message(self, format: str, *args: Any) -> None:
        # Suppress default HTTP logging
        pass


def main() -> None:
    port = 5102
    print(f"Mock server running on http://127.0.0.1:{port}", flush=True)
    server = HTTPServer(("127.0.0.1", port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nMock server stopped", flush=True)
        server.shutdown()
        sys.exit(0)


if __name__ == "__main__":
    main()
