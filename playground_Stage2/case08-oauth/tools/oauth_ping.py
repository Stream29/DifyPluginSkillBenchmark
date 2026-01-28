from collections.abc import Generator
from typing import Any

import httpx
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage


class OauthPingTool(Tool):
    def _invoke(
        self, tool_parameters: dict[str, Any]
    ) -> Generator[ToolInvokeMessage, None, None]:
        access_token = self.runtime.credentials.get("access_token", "")
        # Note: For OAuth tools, system_credentials contains base_url
        # but we may need to pass it differently depending on runtime setup
        base_url = "http://127.0.0.1:5108"

        response = httpx.get(
            f"{base_url}/oauth/ping",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        )
        response.raise_for_status()
        yield self.create_json_message(response.json())
