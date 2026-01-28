from collections.abc import Generator
from typing import Any

import httpx
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage


class PingAuthTool(Tool):
    def _invoke(
        self, tool_parameters: dict[str, Any]
    ) -> Generator[ToolInvokeMessage, None, None]:
        api_key = self.runtime.credentials["api_key"]
        base_url = self.runtime.credentials.get("base_url", "http://127.0.0.1:5107")

        response = httpx.post(
            f"{base_url}/auth/ping",
            json={"api_key": api_key},
            timeout=10,
        )
        response.raise_for_status()
        yield self.create_json_message(response.json())
