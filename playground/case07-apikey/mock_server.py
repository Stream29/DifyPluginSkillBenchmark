"""Mock server for case07-apikey on port 5107."""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler


class Handler(BaseHTTPRequestHandler):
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
        print(f"MOCK_RECEIVED path={self.path} body={body}", flush=True)
        self._send({"ok": True, "path": self.path, "body": body})

    def do_GET(self) -> None:
        print(f"MOCK_RECEIVED path={self.path}", flush=True)
        self._send({"ok": True, "path": self.path})

    def log_message(self, format: str, *args) -> None:
        # Suppress default logging
        pass


if __name__ == "__main__":
    port = 5107
    print(f"Mock server running on http://127.0.0.1:{port}", flush=True)
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
