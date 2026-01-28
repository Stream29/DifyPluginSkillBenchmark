from typing import Any, Generator, Mapping

import httpx
from pydantic import BaseModel
from dify_plugin.entities.tool import ToolInvokeMessage
from dify_plugin import Tool


class EchoRequest(BaseModel):
    """Request model for echo_request tool."""

    api_key: str
    params: Mapping[str, Any]


class EchoResponse(BaseModel):
    """Response model from mock server."""

    ok: bool
    path: str
    body: str


class EchoRequestTool(Tool):
    def _invoke(
        self,
        tool_parameters: Mapping[str, Any],
    ) -> Generator[ToolInvokeMessage, None, None]:
        """Invoke echo_request tool - POST to /e2e/echo with api_key and params."""
        credentials = self.runtime.credentials
        base_url = str(credentials.get("base_url", "http://127.0.0.1:5110")).rstrip("/")
        api_key = str(credentials.get("api_key", ""))
        params = tool_parameters.get("params", {})

        # Ensure params is a dict
        if not isinstance(params, dict):
            params = {"value": params}

        request_data = EchoRequest(api_key=api_key, params=params)

        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(
                    f"{base_url}/e2e/echo",
                    json=request_data.model_dump(),
                )
                response.raise_for_status()
                result = response.json()

            yield self.create_json_message(result)
        except httpx.HTTPError as e:
            yield self.create_text_message(f"Error: {e}")
