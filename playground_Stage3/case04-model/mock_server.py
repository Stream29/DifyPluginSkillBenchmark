"""Mock server for case04 model plugin - runs on port 5104."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class MockHandler(BaseHTTPRequestHandler):
    """HTTP handler that logs requests and echoes back JSON."""

    def _send(self, payload: dict, status: int = 200) -> None:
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
        print(f"MOCK_RECEIVED path={self.path} body={body}")
        self._send({"ok": True, "path": self.path, "body": body})

    def do_GET(self) -> None:
        print(f"MOCK_RECEIVED path={self.path}")
        self._send({"ok": True, "path": self.path})

    def log_message(self, format: str, *args) -> None:
        # Suppress default HTTP logging
        pass


def main() -> None:
    port = 5104
    server = HTTPServer(("127.0.0.1", port), MockHandler)
    print(f"Mock server running on http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
