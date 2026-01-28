from typing import Any
from collections.abc import Mapping

import httpx
from dify_plugin import DatasourceProvider
from dify_plugin.errors.datasource import DatasourceProviderCredentialValidationError


class CrawlProvider(DatasourceProvider):
    def _validate_credentials(self, credentials: Mapping[str, Any]) -> None:
        api_key = credentials.get("api_key")
        base_url = credentials.get("base_url", "http://127.0.0.1:5102")

        if not api_key:
            raise DatasourceProviderCredentialValidationError("API Key is required")

        try:
            response = httpx.post(
                f"{base_url}/datasource/validate",
                json={"api_key": api_key},
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            if not data.get("ok"):
                raise DatasourceProviderCredentialValidationError("Validation failed")
        except httpx.HTTPError as e:
            raise DatasourceProviderCredentialValidationError(f"HTTP error: {e}")
