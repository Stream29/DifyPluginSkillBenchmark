from typing import Any, Generator, Mapping

import httpx
from pydantic import BaseModel
from dify_plugin.entities.tool import ToolInvokeMessage
from dify_plugin import Tool


class FetchDataRequest(BaseModel):
    """Request model for fetch_data tool."""

    item_id: str
    api_key: str


class FetchDataResponse(BaseModel):
    """Response model from mock server."""

    ok: bool
    path: str
    body: str


class FetchDataTool(Tool):
    def _invoke(
        self,
        tool_parameters: Mapping[str, Any],
    ) -> Generator[ToolInvokeMessage, None, None]:
        """Invoke fetch_data tool - POST to /local/data with item_id and api_key."""
        credentials = self.runtime.credentials
        base_url = str(credentials.get("base_url", "http://127.0.0.1:5109")).rstrip("/")
        api_key = str(credentials.get("api_key", ""))
        item_id = str(tool_parameters.get("item_id", ""))

        request_data = FetchDataRequest(item_id=item_id, api_key=api_key)

        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(
                    f"{base_url}/local/data",
                    json=request_data.model_dump(),
                )
                response.raise_for_status()
                result = response.json()

            yield self.create_json_message(result)
        except httpx.HTTPError as e:
            yield self.create_text_message(f"Error: {e}")
