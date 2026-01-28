from collections.abc import Mapping
from typing import Any

import httpx
from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError


class ApikeyProvider(ToolProvider):
    def _validate_credentials(self, credentials: Mapping[str, Any]) -> None:
        api_key = credentials.get("api_key")
        base_url = credentials.get("base_url", "http://127.0.0.1:5107")

        if not api_key:
            raise ToolProviderCredentialValidationError("API Key is required")

        try:
            response = httpx.post(
                f"{base_url}/auth/validate",
                json={"api_key": api_key},
                timeout=10,
            )
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise ToolProviderCredentialValidationError(f"Validation failed: {e}")
