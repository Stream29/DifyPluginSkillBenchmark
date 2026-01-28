"""Proxy Endpoint Implementation."""

import json
import os
from typing import Any

import httpx
from werkzeug import Request, Response
from dify_plugin.interfaces.endpoint import Endpoint


class ProxyEndpoint(Endpoint):
    """Endpoint that forwards POST requests to mock server."""

    def _invoke(
        self,
        request: Request,
        values: dict[str, Any],
        settings: dict[str, Any],
    ) -> Response:
        """Handle incoming request and forward to mock server."""
        # Get base_url from env or settings
        base_url = os.environ.get("BASE_URL") or settings.get(
            "base_url", "http://127.0.0.1:5106"
        )

        # Parse request body
        try:
            data = request.get_json(force=True)
        except Exception:
            return Response(
                response=json.dumps({"error": "Invalid JSON"}),
                status=400,
                mimetype="application/json",
            )

        # Forward to mock server
        try:
            resp = httpx.post(
                f"{base_url}/extension/echo",
                json=data,
                timeout=10,
            )
            resp.raise_for_status()
            result = resp.json()
        except httpx.HTTPError as e:
            return Response(
                response=json.dumps({"error": f"Upstream error: {e}"}),
                status=502,
                mimetype="application/json",
            )

        return Response(
            response=json.dumps(result),
            status=200,
            mimetype="application/json",
        )
