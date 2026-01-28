from typing import Any, Mapping

import httpx
from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from dify_plugin import ToolProvider


class Case10E2EProvider(ToolProvider):
    def _validate_credentials(self, credentials: Mapping[str, Any]) -> None:
        """Validate provider credentials by posting to /e2e/echo."""
        base_url = str(credentials.get("base_url", "http://127.0.0.1:5110")).rstrip("/")
        api_key = str(credentials.get("api_key", ""))

        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(
                    f"{base_url}/e2e/echo",
                    json={"api_key": api_key, "action": "validate"},
                )
                response.raise_for_status()
        except httpx.HTTPError as e:
            raise ToolProviderCredentialValidationError(
                f"Credential validation failed: {e}"
            ) from e
