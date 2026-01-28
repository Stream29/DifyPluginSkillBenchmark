"""Mock Model Provider - validates credentials by posting to mock server."""

import logging
from typing import Mapping

import httpx
from pydantic import BaseModel

from dify_plugin import ModelProvider
from dify_plugin.entities.model import ModelType
from dify_plugin.errors.model import CredentialsValidateFailedError

logger = logging.getLogger(__name__)


class ProviderCredentials(BaseModel):
    """Credentials model for the mock model provider."""

    api_key: str
    base_url: str = "http://127.0.0.1:5104"


class MockModelProvider(ModelProvider):
    """Mock Model Provider that validates credentials via mock server."""

    def validate_provider_credentials(self, credentials: Mapping[str, str]) -> None:
        """
        Validate provider credentials by POSTing to {base_url}/model/validate.
        """
        try:
            creds = ProviderCredentials.model_validate(credentials)

            url = f"{creds.base_url}/model/validate"
            payload = {"api_key": creds.api_key}

            with httpx.Client(timeout=10) as client:
                response = client.post(
                    url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                response.raise_for_status()

            logger.info("Provider credentials validated successfully")

        except httpx.HTTPStatusError as e:
            logger.error(f"Validation HTTP error: {e.response.status_code}")
            raise CredentialsValidateFailedError(
                f"Validation failed: HTTP {e.response.status_code}"
            )
        except httpx.RequestError as e:
            logger.error(f"Validation request error: {e}")
            raise CredentialsValidateFailedError(f"Connection error: {e}")
        except Exception as e:
            logger.exception("Unexpected error during validation")
            raise CredentialsValidateFailedError(str(e))
