from collections.abc import Generator, Mapping
from typing import Any

import httpx
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from dify_plugin.errors.tool import ToolInvokeError


class SearchTool(Tool):
    def _invoke(
        self, tool_parameters: Mapping[str, Any]
    ) -> Generator[ToolInvokeMessage, None, None]:
        query = tool_parameters.get("query", "")
        limit = tool_parameters.get("limit", 10)

        if not query:
            raise ValueError("Query is required")

        credentials = self.runtime.credentials
        api_key = credentials.get("api_key")
        base_url = credentials.get("base_url", "http://127.0.0.1:5101")

        try:
            response = httpx.post(
                f"{base_url}/tool/search",
                json={"api_key": api_key, "query": query, "limit": limit},
                timeout=30,
            )
            response.raise_for_status()
            result = response.json()
            yield self.create_json_message(result)
        except httpx.HTTPError as e:
            raise ToolInvokeError(f"API error: {e}")
