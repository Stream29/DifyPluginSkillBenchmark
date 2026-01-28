from typing import Any
from collections.abc import Mapping

import httpx
from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError


class SearchProvider(ToolProvider):
    def _validate_credentials(self, credentials: Mapping[str, Any]) -> None:
        api_key = credentials.get("api_key")
        base_url = credentials.get("base_url", "http://127.0.0.1:5101")

        if not api_key:
            raise ToolProviderCredentialValidationError("API Key is required")

        try:
            response = httpx.post(
                f"{base_url}/tool/validate",
                json={"api_key": api_key},
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            if not data.get("ok"):
                raise ToolProviderCredentialValidationError("Validation failed")
        except httpx.HTTPError as e:
            raise ToolProviderCredentialValidationError(f"HTTP error: {e}")
